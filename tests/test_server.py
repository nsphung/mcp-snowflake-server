import asyncio
import importlib.metadata
import logging
import os
import pathlib
import re
import tomllib
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp import Client, MCPError, types

from mcp_snowflake_server.db_client import QueryResult, SnowflakeDB
from mcp_snowflake_server.server import (
    Tool,
    _build_exclusion_config,
    _build_server,
    _dispatch_tool_call,
    _load_exclusion_from_file,
    _resolve_resource,
    _setup_logging,
    handle_append_insight,
    handle_create_table,
    handle_describe_table,
    handle_list_databases,
    handle_list_schemas,
    handle_list_tables,
    handle_read_query,
    handle_tool_errors,
    handle_write_query,
    main as server_main,
    prefetch_tables,
)
from mcp_snowflake_server.write_detector import SQLWriteDetector


type _Response = types.TextContent | types.ImageContent | types.EmbeddedResource


_FILE_TRANSFER_QUERIES = [
    "COPY INTO t FROM @mystage",
    "COPY INTO @mystage/out FROM (SELECT 1)",
    "COPY INTO 's3://example-bucket/out/' FROM (SELECT 1)",
    "COPY FILES INTO @target FROM @source",
    "PUT file:///tmp/input.csv @mystage",
    "GET @mystage file:///tmp/output/",
    "REMOVE @mystage",
    "RM @mystage/file",
    "UNLOAD example",
]


def _text(content: types.ContentBlock) -> str:
    assert isinstance(content, types.TextContent)
    return str(content.text)


def _bounded_db(notice: str | None = None) -> MagicMock:
    db = MagicMock(spec=SnowflakeDB)
    db.execute_bounded_query = AsyncMock(
        return_value=QueryResult(rows=[{"RESULT": 1}], data_id="data-id", notice=notice)
    )
    return db


def _assert_forwarded(db: MagicMock, query: str) -> None:
    db.execute_bounded_query.assert_awaited_once_with(query, max_rows=None, max_bytes=None)


# ── handle_tool_errors decorator ──────────────────────────────────────────────


async def test_handle_tool_errors_passes_through() -> None:
    @handle_tool_errors
    async def ok_func(x: str) -> list[_Response]:
        return [types.TextContent(type="text", text=x)]

    result = await ok_func("hello")
    assert not result.is_error
    assert _text(result.content[0]) == "hello"


async def test_handle_tool_errors_catches_exception() -> None:
    @handle_tool_errors
    async def bad_func() -> list[_Response]:
        raise RuntimeError("boom")

    result = await bad_func()
    assert result.is_error
    assert len(result.content) == 1
    assert "Error:" in _text(result.content[0])
    assert "boom" in _text(result.content[0])


# ── handle_list_databases ─────────────────────────────────────────────────────


async def test_list_databases_basic(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW TERSE DATABASES"] = lambda s: s.create_dataframe(
        [["DB1"], ["DB2"]], schema=["DATABASE_NAME"]
    )
    results = await handle_list_databases(None, fake_db)
    assert any(isinstance(r, types.TextContent) for r in results)
    assert any(isinstance(r, types.EmbeddedResource) for r in results)
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "DB1" in text


async def test_list_databases_exclusion(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW TERSE DATABASES"] = lambda s: s.create_dataframe(
        [["MYDB"], ["TESTDB"]], schema=["DATABASE_NAME"]
    )
    results = await handle_list_databases(
        None, fake_db, exclusion_config={"databases": ["test"], "schemas": [], "tables": []}
    )
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "MYDB" in text
    assert "TESTDB" not in text


async def test_list_databases_exclude_json(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW TERSE DATABASES"] = lambda s: s.create_dataframe(
        [["DB1"]], schema=["DATABASE_NAME"]
    )
    results = await handle_list_databases(None, fake_db, exclude_json_results=True)
    assert not any(isinstance(r, types.EmbeddedResource) for r in results)


# ── handle_list_schemas ───────────────────────────────────────────────────────


async def test_list_schemas_missing_database_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Missing required 'database'"):
        await handle_list_schemas(None, db)


async def test_list_schemas_invalid_identifier_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Invalid Snowflake identifier"):
        await handle_list_schemas({"database": "a;DROP"}, db)


async def test_list_schemas_basic(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW TERSE SCHEMAS"] = lambda s: s.create_dataframe(
        [["PUBLIC"], ["PRIVATE"]], schema=["SCHEMA_NAME"]
    )
    results = await handle_list_schemas({"database": "mydb"}, fake_db)
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "PUBLIC" in text


async def test_list_schemas_exclusion(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW TERSE SCHEMAS"] = lambda s: s.create_dataframe(
        [["PUBLIC"], ["PRIVATE"]], schema=["SCHEMA_NAME"]
    )
    results = await handle_list_schemas(
        {"database": "mydb"},
        fake_db,
        exclusion_config={"databases": [], "schemas": ["priv"], "tables": []},
    )
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "PUBLIC" in text
    assert "PRIVATE" not in text


async def test_list_schemas_exclude_json(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW TERSE SCHEMAS"] = lambda s: s.create_dataframe(
        [["PUBLIC"]], schema=["SCHEMA_NAME"]
    )
    results = await handle_list_schemas({"database": "mydb"}, fake_db, exclude_json_results=True)
    assert not any(isinstance(r, types.EmbeddedResource) for r in results)


# ── handle_list_tables ────────────────────────────────────────────────────────


async def test_list_tables_missing_params_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Missing required"):
        await handle_list_tables({"database": "mydb"}, db)


async def test_list_tables_invalid_schema_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Invalid Snowflake identifier"):
        await handle_list_tables({"database": "mydb", "schema": "bad-schema"}, db)


_TABLE_COLS = ["TABLE_CATALOG", "TABLE_SCHEMA", "TABLE_NAME", "COMMENT"]


async def test_list_tables_basic(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW OBJECTS IN SCHEMA"] = lambda s: s.create_dataframe(
        [["MYDB", "PUBLIC", "ORDERS", "comment"]], schema=_TABLE_COLS
    )
    results = await handle_list_tables({"database": "mydb", "schema": "public"}, fake_db)
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "ORDERS" in text
    assert "truncated" not in text


async def test_list_tables_flags_show_row_limit(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW OBJECTS IN SCHEMA"] = lambda s: s.create_dataframe(
        [["MYDB", "PUBLIC", f"T{i}", None] for i in range(10_000)], schema=_TABLE_COLS
    )
    results = await handle_list_tables(
        {"database": "mydb", "schema": "public"}, fake_db, exclude_json_results=True
    )
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "truncated: true" in text
    assert "SHOW returns at most 10000 rows" in text


async def test_list_tables_exclusion(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW OBJECTS IN SCHEMA"] = lambda s: s.create_dataframe(
        [["MYDB", "PUBLIC", "ORDERS", "ok"], ["MYDB", "PUBLIC", "TMP_TABLE", "tmp"]],
        schema=_TABLE_COLS,
    )
    results = await handle_list_tables(
        {"database": "mydb", "schema": "public"},
        fake_db,
        exclusion_config={"databases": [], "schemas": [], "tables": ["tmp"]},
    )
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "ORDERS" in text
    assert "TMP_TABLE" not in text


async def test_list_tables_exclude_json(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SHOW OBJECTS IN SCHEMA"] = lambda s: s.create_dataframe(
        [["MYDB", "PUBLIC", "ORDERS", "comment"]], schema=_TABLE_COLS
    )
    results = await handle_list_tables(
        {"database": "mydb", "schema": "public"}, fake_db, exclude_json_results=True
    )
    assert not any(isinstance(r, types.EmbeddedResource) for r in results)


# ── handle_describe_table ─────────────────────────────────────────────────────


async def test_describe_table_missing_arg_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Missing table_name"):
        await handle_describe_table(None, db)


async def test_describe_table_not_fully_qualified_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="fully qualified"):
        await handle_describe_table({"table_name": "schema.table"}, db)


async def test_describe_table_invalid_identifier_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Invalid Snowflake identifier"):
        await handle_describe_table({"table_name": "db.schema.bad-table"}, db)


async def test_describe_table_basic(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["DESCRIBE TABLE"] = lambda s: s.create_dataframe(
        [["ID", None, "NO", "NUMBER(38,0)", "pk"]],
        schema=["COLUMN_NAME", "COLUMN_DEFAULT", "IS_NULLABLE", "DATA_TYPE", "COMMENT"],
    )
    results = await handle_describe_table({"table_name": "mydb.public.orders"}, fake_db)
    text = next(r for r in results if isinstance(r, types.TextContent)).text
    assert "ID" in text


async def test_describe_table_quotes_identifiers_and_normalizes_type() -> None:
    db = _bounded_db()
    await handle_describe_table({"table_name": "from.select.order"}, db, exclude_json_results=True)
    query = db.execute_bounded_query.await_args.args[0]
    assert 'DESCRIBE TABLE "FROM"."SELECT"."ORDER"' in query
    assert (
        "IFF(SPLIT_PART(\"type\", '(', 1) = 'VARCHAR', 'TEXT', SPLIT_PART(\"type\", '(', 1))"
        in query
    )


async def test_show_tools_quote_identifiers_and_cap_rows() -> None:
    db = _bounded_db()
    await handle_list_databases(None, db, exclude_json_results=True)
    await handle_list_schemas({"database": "order"}, db, exclude_json_results=True)
    await handle_list_tables(
        {"database": "order", "schema": "select"}, db, exclude_json_results=True
    )
    databases, schemas, tables = (c.args[0] for c in db.execute_bounded_query.await_args_list)
    assert "SHOW TERSE DATABASES LIMIT 10000 " in databases
    assert 'SHOW TERSE SCHEMAS IN DATABASE "ORDER" LIMIT 10000 ' in schemas
    assert 'SHOW OBJECTS IN SCHEMA "ORDER"."SELECT"' in tables


async def test_prefetch_tables_quotes_database() -> None:
    db = MagicMock(spec=SnowflakeDB)
    db.execute_query = AsyncMock(return_value=([], "data-id"))
    await prefetch_tables(db, {"database": "order", "schema": "public"})
    for call in db.execute_query.await_args_list:
        assert '"ORDER".information_schema.' in call.args[0]


async def test_describe_table_exclude_json(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["DESCRIBE TABLE"] = lambda s: s.create_dataframe(
        [["ID", None, "YES", "NUMBER(38,0)", None]],
        schema=["COLUMN_NAME", "COLUMN_DEFAULT", "IS_NULLABLE", "DATA_TYPE", "COMMENT"],
    )
    results = await handle_describe_table(
        {"table_name": "mydb.public.orders"}, fake_db, exclude_json_results=True
    )
    assert not any(isinstance(r, types.EmbeddedResource) for r in results)


# ── handle_read_query ─────────────────────────────────────────────────────────


async def test_read_query_blocks_write() -> None:
    db = MagicMock(spec=SnowflakeDB)
    detector = SQLWriteDetector()
    with pytest.raises(ValueError, match="write operations"):
        await handle_read_query({"query": "INSERT INTO foo VALUES (1)"}, db, detector)


async def test_read_query_blocks_grant() -> None:
    db = _bounded_db()
    detector = SQLWriteDetector()
    with pytest.raises(ValueError, match="write operations"):
        await handle_read_query(
            {"query": "GRANT SELECT ON TABLE secret TO ROLE analyst"}, db, detector
        )
    db.execute_bounded_query.assert_not_called()


async def test_read_query_blocks_select_with_writable_cte() -> None:
    db = _bounded_db()
    detector = SQLWriteDetector()
    query = "WITH changed AS (DELETE FROM t RETURNING *) SELECT * FROM changed"

    analysis = detector.analyze_query(query)
    assert analysis["has_cte_write"] is True
    assert "DELETE" in analysis["write_operations"]
    with pytest.raises(ValueError, match="single SELECT"):
        await handle_read_query({"query": query}, db, detector)
    db.execute_bounded_query.assert_not_called()


@pytest.mark.parametrize(
    "query",
    [
        "COPY INTO t FROM @mystage",
        "REMOVE @mystage",
        "SELECT SYSTEM$CANCEL_QUERY('query-id')",
        "SELECT unknown_udf(1)",
        "SELECT STRING_AGG('a', ',')",
        "SELECT TRY_CONVERT('1', NUMBER) FROM (SELECT 2 AS NUMBER)",
        "SELECT db.schema.exists(SELECT 1)",
        "SELECT * INTO t2 FROM t",
        "SELECT db.public.lateral(1)",
        "WITH x(n) AS (SELECT db.public.lateral(1)) SELECT * FROM x",
        "SELECT 1; USE ROLE ACCOUNTADMIN",
    ],
)
async def test_read_query_rejects_unsupported_sql_without_execution(query: str) -> None:
    db = _bounded_db()
    with pytest.raises(ValueError, match="single SELECT"):
        await handle_read_query({"query": query}, db, SQLWriteDetector())
    db.execute_bounded_query.assert_not_called()


@pytest.mark.parametrize("query", _FILE_TRANSFER_QUERIES)
@pytest.mark.parametrize("form", ["plain", "comments", "multiple"])
async def test_read_query_blocks_file_transfers(query: str, form: str) -> None:
    if form == "comments":
        query = f"/* transfer */ {query.lower()}; -- trailing comment"
    elif form == "multiple":
        query = f"SELECT 1; {query};"
    db = _bounded_db()
    with pytest.raises(ValueError, match="single SELECT"):
        await handle_read_query({"query": query}, db, SQLWriteDetector())
    db.execute_bounded_query.assert_not_called()


@pytest.mark.parametrize("query", ["SELECT GET(v, 'key') FROM t", "SELECT (GET(v, 'key')) FROM t"])
async def test_read_query_forwards_get_function_unchanged(query: str) -> None:
    db = _bounded_db()
    await handle_read_query({"query": query}, db, SQLWriteDetector())
    _assert_forwarded(db, query)


async def test_read_query_forwards_cte_column_list_unchanged() -> None:
    db = _bounded_db()
    query = "WITH x(n) AS (SELECT 1) SELECT * FROM x"
    await handle_read_query({"query": query}, db, SQLWriteDetector())
    _assert_forwarded(db, query)


@pytest.mark.parametrize(
    "query",
    [
        "SELECT TYPEOF(BB_ID) AS bb_id_type, ARRAY_SIZE(BB_ID) AS bb_id_count "
        "FROM MY_DB.MY_SCH.MY_TABLE "
        "WHERE BB_ID IS NOT NULL LIMIT 5",
        "SELECT v, TYPEOF(v) AS json_type, OBJECT_KEYS(v) AS top_level_keys "
        "FROM db.schema.t WHERE v IS NOT NULL LIMIT 5",
        "SELECT EXISTS (SELECT 1)",
        "SELECT TO_DATE('2024-01-01', 'YYYY-MM-DD')",
    ],
)
async def test_read_query_forwards_expanded_reads_unchanged(query: str) -> None:
    db = _bounded_db()
    await handle_read_query({"query": query}, db, SQLWriteDetector())
    _assert_forwarded(db, query)


async def test_read_query_forwards_session_context_unchanged() -> None:
    db = _bounded_db()
    query = (
        "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), "
        "CURRENT_DATABASE(), CURRENT_SCHEMA()"
    )
    await handle_read_query({"query": query}, db, SQLWriteDetector())
    _assert_forwarded(db, query)


async def test_read_query_forwards_json_path_unchanged() -> None:
    db = _bounded_db()
    query = "SELECT v:use FROM t"
    await handle_read_query({"query": query}, db, SQLWriteDetector())
    _assert_forwarded(db, query)


async def test_read_query_missing_arg_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    detector = SQLWriteDetector()
    with pytest.raises(ValueError, match="Missing query"):
        await handle_read_query(None, db, detector)


async def test_read_query_basic(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SELECT 1"] = lambda s: s.create_dataframe([[1]], schema=["V"])
    detector = SQLWriteDetector()
    results = await handle_read_query({"query": "SELECT 1"}, fake_db, detector)
    assert any(isinstance(r, types.TextContent) for r in results)


async def test_read_query_exclude_json(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SELECT 1"] = lambda s: s.create_dataframe([[1]], schema=["V"])
    detector = SQLWriteDetector()
    results = await handle_read_query(
        {"query": "SELECT 1"}, fake_db, detector, exclude_json_results=True
    )
    assert not any(isinstance(r, types.EmbeddedResource) for r in results)


async def test_read_query_exclude_json_skips_json_serialization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    to_json = MagicMock()
    monkeypatch.setattr("mcp_snowflake_server.server.to_json", to_json)
    await handle_read_query(
        {"query": "SELECT 1"}, _bounded_db(), SQLWriteDetector(), exclude_json_results=True
    )
    to_json.assert_not_called()


@pytest.mark.parametrize(("exclude_json", "expected_bytes"), [(True, 1000), (False, 500)])
async def test_read_query_passes_limits(exclude_json: bool, expected_bytes: int) -> None:
    db = _bounded_db()
    await handle_read_query(
        {"query": "SELECT 1"},
        db,
        SQLWriteDetector(),
        exclude_json_results=exclude_json,
        max_rows=10,
        max_result_bytes=1000,
    )
    db.execute_bounded_query.assert_awaited_once_with(
        "SELECT 1", max_rows=10, max_bytes=expected_bytes
    )


async def test_read_query_truncation_notice_in_text_and_json() -> None:
    db = _bounded_db(notice="Result truncated at 1 rows")
    results = await handle_read_query({"query": "SELECT 1"}, db, SQLWriteDetector())
    text = _text(results[0])
    assert text.startswith("truncated: true\nnotice: Result truncated at 1 rows")
    resource = results[1]
    assert isinstance(resource, types.EmbeddedResource)
    assert isinstance(resource.resource, types.TextResourceContents)
    assert '"truncated": true' in resource.resource.text


async def test_read_query_no_notice_when_not_truncated() -> None:
    results = await handle_read_query({"query": "SELECT 1"}, _bounded_db(), SQLWriteDetector())
    assert "truncated" not in _text(results[0])


async def test_read_query_row_limit_end_to_end(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SELECT N"] = lambda s: s.create_dataframe([[i] for i in range(5)], schema=["N"])
    results = await handle_read_query(
        {"query": "SELECT N FROM t"}, fake_db, SQLWriteDetector(), max_rows=2
    )
    text = _text(results[0])
    assert "Result truncated at 2 rows (max_rows=2)" in text
    assert "N: 2" not in text


async def test_read_query_row_limit_with_trailing_semicolon(
    fake_db: SnowflakeDB, patched_sql: dict
) -> None:
    patched_sql["SELECT N"] = lambda s: s.create_dataframe([[i] for i in range(3)], schema=["N"])
    results = await handle_read_query(
        {"query": "SELECT N FROM t;"}, fake_db, SQLWriteDetector(), max_rows=2
    )
    text = _text(results[0])
    assert "Result truncated at 2 rows (max_rows=2)" in text
    assert "N: 2" not in text


async def test_read_query_byte_limit_end_to_end(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SELECT P"] = lambda s: s.create_dataframe(
        [[i, "x" * 1000] for i in range(3)], schema=["N", "P"]
    )
    results = await handle_read_query(
        {"query": "SELECT P FROM t"},
        fake_db,
        SQLWriteDetector(),
        exclude_json_results=True,
        max_result_bytes=1500,
    )
    assert len(results) == 1
    text = _text(results[0])
    assert "Result truncated at 1 rows" in text
    assert "byte budget=1500" in text


# ── handle_append_insight ─────────────────────────────────────────────────────


async def test_append_insight_missing_arg_raises() -> None:
    db = SnowflakeDB({})
    mock_server = MagicMock()
    with pytest.raises(ValueError, match="Missing insight"):
        await handle_append_insight(None, db, None, None, mock_server)


async def test_append_insight_updates_resource() -> None:
    db = SnowflakeDB({})
    mock_ctx = MagicMock()
    mock_ctx.session.send_resource_updated = AsyncMock()
    result = await handle_append_insight({"insight": "new finding"}, db, None, None, mock_ctx)
    assert _text(result[0]) == "Insight added to memo"
    assert "new finding" in db.get_memo()
    mock_ctx.session.send_resource_updated.assert_awaited_once_with("memo://insights")


# ── handle_write_query ────────────────────────────────────────────────────────


async def test_write_query_not_allowed_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="not allowed"):
        await handle_write_query({"query": "INSERT INTO foo VALUES (1)"}, db, None, False, None)


async def test_write_query_select_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="SELECT queries are not allowed"):
        await handle_write_query({"query": "SELECT 1"}, db, None, True, None)


async def test_write_query_missing_arg_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Missing query"):
        await handle_write_query(None, db, None, True, None)


async def test_write_query_executes(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["INSERT"] = lambda s: s.create_dataframe([[1]], schema=["N"])
    results = await handle_write_query(
        {"query": "INSERT INTO foo VALUES (1)"}, fake_db, None, True, None
    )
    assert any(isinstance(r, types.TextContent) for r in results)


# ── handle_create_table ───────────────────────────────────────────────────────


async def test_create_table_not_allowed_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="not allowed"):
        await handle_create_table({"query": "CREATE TABLE t (id INT)"}, db, None, False, None)


async def test_create_table_wrong_statement_raises() -> None:
    db = MagicMock(spec=SnowflakeDB)
    with pytest.raises(ValueError, match="Only CREATE TABLE"):
        await handle_create_table({"query": "DROP TABLE t"}, db, None, True, None)


@pytest.mark.parametrize("arguments", [None, {}, {"other": "CREATE TABLE t (id INT)"}])
async def test_create_table_missing_query_raises(arguments: dict[str, str] | None) -> None:
    db = MagicMock(spec=SnowflakeDB)
    db.execute_query = AsyncMock()
    with pytest.raises(ValueError, match="Missing query argument"):
        await handle_create_table(arguments, db, None, True, None)
    db.execute_query.assert_not_called()


async def test_create_table_executes(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["CREATE TABLE"] = lambda s: s.create_dataframe([[1]], schema=["N"])
    results = await handle_create_table(
        {"query": "CREATE TABLE t (id INT)"}, fake_db, None, True, None
    )
    assert "Table created successfully" in _text(results[0])


# ── _build_exclusion_config ───────────────────────────────────────────────────


def test_build_exclusion_config_no_file_no_patterns() -> None:
    result = _build_exclusion_config(None, None)
    assert result == {"databases": [], "schemas": [], "tables": []}


def test_build_exclusion_config_with_patterns() -> None:
    result = _build_exclusion_config(None, {"databases": ["test"], "schemas": []})
    assert "test" in result["databases"]
    assert result["schemas"] == []
    assert result["tables"] == []


def test_build_exclusion_config_missing_file(tmp_path: pathlib.Path) -> None:
    result = _build_exclusion_config(str(tmp_path / "nonexistent.json"), None)
    assert result == {"databases": [], "schemas": [], "tables": []}


def test_build_exclusion_config_valid_file(tmp_path: pathlib.Path) -> None:
    config_file = tmp_path / "config.json"
    config_file.write_text(
        '{"exclude_patterns": {"databases": ["prod"], "schemas": [], "tables": []}}'
    )
    result = _build_exclusion_config(str(config_file), {"databases": ["dev"]})
    assert "prod" in result["databases"]
    assert "dev" in result["databases"]


def test_load_exclusion_non_object_returns_empty(tmp_path: pathlib.Path) -> None:
    config_file = tmp_path / "list.json"
    config_file.write_text("[1, 2, 3]")
    assert _load_exclusion_from_file(str(config_file)) == {}


def test_load_exclusion_invalid_json_returns_empty(tmp_path: pathlib.Path) -> None:
    config_file = tmp_path / "broken.json"
    config_file.write_text("{ not-json ")
    assert _load_exclusion_from_file(str(config_file)) == {}


def test_load_exclusion_missing_pattern_returns_empty(tmp_path: pathlib.Path) -> None:
    config_file = tmp_path / "config.json"
    config_file.write_text('{"hello": "world"}')
    assert _load_exclusion_from_file(str(config_file)) == {}


def test_setup_logging_adds_file_handler_once(tmp_path: pathlib.Path) -> None:
    logger = logging.getLogger("mcp_snowflake_server")
    old_level = logger.level
    _setup_logging(str(tmp_path), "INFO")
    _setup_logging(str(tmp_path), "INFO")
    file_handlers = [h for h in logger.handlers if isinstance(h, logging.FileHandler)]
    try:
        assert len(file_handlers) == 1
        logger.info("hello")
    finally:
        for h in file_handlers:
            logger.removeHandler(h)
            h.close()
        logger.setLevel(old_level)

    log_lines = (tmp_path / "mcp_snowflake_server.log").read_text().splitlines()
    assert len(log_lines) == 1
    match = re.match(
        r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{2}:\d{2} "
        r"\[(\d+)\] - mcp_snowflake_server - INFO - hello$",
        log_lines[0],
    )
    assert match is not None, log_lines[0]
    assert int(match.group(1)) == os.getpid()


# ── _resolve_resource ─────────────────────────────────────────────────────────


def test_resolve_resource_memo() -> None:
    db = SnowflakeDB({})
    db.add_insight("hello")
    result = _resolve_resource("memo://insights", db, {})
    assert "hello" in result


def test_resolve_resource_table() -> None:
    db = SnowflakeDB({})
    tables_info: dict[str, object] = {"ORDERS": {"TABLE_NAME": "ORDERS", "COLUMNS": {}}}
    result = _resolve_resource("context://table/ORDERS", db, tables_info)
    assert "ORDERS" in result


def test_resolve_resource_unknown_table_raises() -> None:
    db = SnowflakeDB({})
    with pytest.raises(ValueError, match="Unknown table"):
        _resolve_resource("context://table/MISSING", db, {})


def test_resolve_resource_unknown_uri_raises() -> None:
    db = SnowflakeDB({})
    with pytest.raises(ValueError, match="Unknown resource"):
        _resolve_resource("unknown://foo", db, {})


# ── prefetch_tables ───────────────────────────────────────────────────────────


async def test_prefetch_tables_basic(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["information_schema.tables"] = lambda s: s.create_dataframe(
        [["ORDERS", "orders table"]], schema=["TABLE_NAME", "COMMENT"]
    )
    patched_sql["information_schema.columns"] = lambda s: s.create_dataframe(
        [["ORDERS", "ID", "NUMBER", "pk"]],
        schema=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "COMMENT"],
    )
    result = await prefetch_tables(fake_db, {"database": "mydb", "schema": "public"})
    assert "ORDERS" in result
    orders = cast(dict[str, object], result["ORDERS"])
    columns = cast(dict[str, object], orders["COLUMNS"])
    assert "ID" in columns


async def test_prefetch_tables_skips_columns_of_unknown_tables(
    fake_db: SnowflakeDB, patched_sql: dict
) -> None:
    patched_sql["information_schema.tables"] = lambda s: s.create_dataframe(
        [["ORDERS", None]], schema=["TABLE_NAME", "COMMENT"]
    )
    patched_sql["information_schema.columns"] = lambda s: s.create_dataframe(
        [["NEW_TABLE", "X", "NUMBER", None], ["ORDERS", "ID", "NUMBER", None]],
        schema=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "COMMENT"],
    )
    result = await prefetch_tables(fake_db, {"database": "mydb", "schema": "public"})
    assert list(result) == ["ORDERS"]
    orders = cast(dict[str, object], result["ORDERS"])
    assert list(cast(dict[str, object], orders["COLUMNS"])) == ["ID"]


async def test_prefetch_tables_cancels_sibling_query_on_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = SnowflakeDB({})
    sibling_cancelled = asyncio.Event()

    async def fake_execute_query(query: str) -> tuple[list[dict[str, object]], str]:
        if "information_schema.tables" in query:
            await asyncio.sleep(0)
            raise RuntimeError("tables failed")
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            sibling_cancelled.set()
            raise
        raise AssertionError("unreachable")

    monkeypatch.setattr(db, "execute_query", fake_execute_query)
    with pytest.raises(RuntimeError, match="tables failed"):
        await prefetch_tables(db, {"database": "mydb", "schema": "public"})
    assert sibling_cancelled.is_set()


async def test_prefetch_tables_invalid_credentials_raises(fake_db: SnowflakeDB) -> None:
    with pytest.raises(Exception):
        await prefetch_tables(fake_db, {})


# ── _dispatch_tool_call ───────────────────────────────────────────────────────


async def test_dispatch_tool_call_excluded_tool() -> None:
    db = SnowflakeDB({})
    result = await _dispatch_tool_call(
        "read_query",
        {"query": "SELECT 1"},
        db,
        [],
        ["read_query"],
        exclusion_config={"databases": [], "schemas": [], "tables": []},
        allow_write=False,
        write_detector=SQLWriteDetector(),
        ctx=MagicMock(),
        exclude_json_results=False,
    )
    assert "excluded" in _text(result[0])


async def test_dispatch_tool_call_unknown_tool_raises() -> None:
    db = SnowflakeDB({})
    with pytest.raises(ValueError, match="Unknown tool"):
        await _dispatch_tool_call(
            "missing",
            {},
            db,
            [],
            [],
            exclusion_config={"databases": [], "schemas": [], "tables": []},
            allow_write=False,
            write_detector=SQLWriteDetector(),
            ctx=MagicMock(),
            exclude_json_results=False,
        )


async def test_dispatch_tool_call_list_path_passes_exclusion() -> None:
    db = SnowflakeDB({})
    handler = AsyncMock(return_value=[types.TextContent(type="text", text="ok")])
    allowed_tools = [
        Tool(
            name="list_databases", description="d", input_schema={"type": "object"}, handler=handler
        )
    ]
    exclusion = {"databases": ["tmp"], "schemas": [], "tables": []}
    await _dispatch_tool_call(
        "list_databases",
        {},
        db,
        allowed_tools,
        [],
        exclusion_config=exclusion,
        allow_write=False,
        write_detector=SQLWriteDetector(),
        ctx=MagicMock(),
        exclude_json_results=True,
    )
    assert handler.await_count == 1
    assert handler.await_args_list[0].kwargs["exclusion_config"] == exclusion
    assert handler.await_args_list[0].kwargs["exclude_json_results"] is True
    assert handler.await_args_list[0].kwargs["max_rows"] is None
    assert handler.await_args_list[0].kwargs["max_result_bytes"] is None


# ── _build_server / server.main ──────────────────────────────────────────────


class _FakeServer:
    def __init__(self, _name: str = "fake", **handlers: object) -> None:
        self.handlers = handlers

    def create_initialization_options(self) -> None:
        return None

    async def run(self, read_stream: object, write_stream: object, init_options: object) -> None:
        return None


async def test_build_server_handlers_via_in_memory_client() -> None:
    db = SnowflakeDB({})
    detector = SQLWriteDetector()
    handler = AsyncMock(return_value=[types.TextContent(type="text", text="ok")])
    allowed_tools = [
        Tool(
            name="read_query",
            description="Run query",
            input_schema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
            handler=handler,
        ),
        Tool(
            name="append_insight",
            description="Add insight",
            input_schema={"type": "object"},
            handler=handle_append_insight,
        ),
    ]
    server = _build_server(
        db,
        {"ORDERS": {"TABLE_NAME": "ORDERS", "COLUMNS": {}}},
        allowed_tools,
        [],
        exclusion_config={"databases": [], "schemas": [], "tables": []},
        allow_write=False,
        write_detector=detector,
        exclude_json_results=False,
    )

    async with Client(server) as client:
        resources = (await client.list_resources()).resources
        assert [r.uri for r in resources] == ["memo://insights", "context://table/ORDERS"]

        table = await client.read_resource("context://table/ORDERS")
        assert "ORDERS" in cast(types.TextResourceContents, table.contents[0]).text
        with pytest.raises(MCPError, match="Unknown resource"):
            await client.read_resource("unknown://foo")

        assert (await client.list_prompts()).prompts == []
        with pytest.raises(MCPError, match="Unknown prompt"):
            await client.get_prompt("missing")

        tools = (await client.list_tools()).tools
        assert {t.name for t in tools} == {"read_query", "append_insight"}

        result = await client.call_tool("read_query", {"query": "SELECT 1"})
        assert not result.is_error
        assert _text(cast(_Response, result.content[0])) == "ok"
        args = handler.await_args
        assert args is not None
        assert args.args[:4] == ({"query": "SELECT 1"}, db, detector, False)

        insight = await client.call_tool("append_insight", {"insight": "found it"})
        assert not insight.is_error
        assert "found it" in db.get_memo()

        error_result = await client.call_tool("missing", {})
        assert error_result.is_error
        assert "Unknown tool" in _text(cast(_Response, error_result.content[0]))

        invalid = await client.call_tool("read_query", {"query": 1})
        assert invalid.is_error
        assert "Invalid arguments" in _text(cast(_Response, invalid.content[0]))
        assert handler.await_count == 1


async def test_server_main_runs_with_fake_stdio(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeDB:
        closed = False

        def __init__(self, connection_config: dict[str, str]) -> None:
            self.connection_config = connection_config

        def start_init_connection(self) -> asyncio.Task[None]:
            return asyncio.create_task(asyncio.sleep(0))

        async def aclose(self) -> None:
            _FakeDB.closed = True

    @asynccontextmanager
    async def _fake_stdio_server() -> AsyncGenerator[tuple[str, str]]:
        yield ("read", "write")

    monkeypatch.setattr("mcp_snowflake_server.server.SnowflakeDB", _FakeDB)
    monkeypatch.setattr("mcp_snowflake_server.server.Server", _FakeServer)
    monkeypatch.setattr(
        "mcp_snowflake_server.server.mcp.server.stdio.stdio_server", _fake_stdio_server
    )
    monkeypatch.setattr("mcp_snowflake_server.server.importlib.metadata.version", lambda _: "0.0.0")

    await server_main(
        allow_write=False,
        connection_args={"database": "MYDB", "schema": "PUBLIC"},
        prefetch=False,
        exclude_tools=["write_query"],
        exclude_patterns={"tables": ["tmp"]},
        exclude_json_results=True,
    )
    assert _FakeDB.closed


async def test_server_main_closes_session_when_prefetch_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conn = MagicMock()
    conn.is_closed.return_value = False
    conn.expired = False
    conn.close = AsyncMock()
    cur = MagicMock()
    error = RuntimeError("metadata query failed")
    cur.execute = AsyncMock(side_effect=error)
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=cur)
    cm.__aexit__ = AsyncMock(return_value=None)
    conn.cursor.return_value = cm
    connect = AsyncMock(return_value=conn)
    monkeypatch.setattr("mcp_snowflake_server.db_client.sf_aio.connect", connect)

    with pytest.raises(RuntimeError) as exc_info:
        await server_main(connection_args={"database": "MYDB", "schema": "PUBLIC"}, prefetch=True)

    assert exc_info.value is error
    connect.assert_awaited_once()
    assert cur.execute.await_count == 2  # noqa: PLR2004
    conn.close.assert_awaited_once()


async def test_server_main_cancels_pending_connection_when_prefetch_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connect = AsyncMock()
    monkeypatch.setattr("mcp_snowflake_server.db_client.sf_aio.connect", connect)

    with pytest.raises(ValueError, match="Invalid Snowflake identifier"):
        await server_main(
            connection_args={"database": "bad-name", "schema": "PUBLIC"}, prefetch=True
        )

    # let a queued connect run if cancel() regressed
    await asyncio.sleep(0)
    connect.assert_not_called()


@pytest.mark.parametrize(
    ("allow_write", "excluded", "expected_tools"),
    [
        (
            True,
            [],
            {
                "list_databases",
                "list_schemas",
                "list_tables",
                "describe_table",
                "read_query",
                "append_insight",
                "write_query",
                "create_table",
            },
        ),
        (
            True,
            ["write_query", "read_query"],
            {
                "list_databases",
                "list_schemas",
                "list_tables",
                "describe_table",
                "append_insight",
                "create_table",
            },
        ),
        (
            True,
            ["create_table"],
            {
                "list_databases",
                "list_schemas",
                "list_tables",
                "describe_table",
                "read_query",
                "append_insight",
                "write_query",
            },
        ),
        (
            False,
            [],
            {
                "list_databases",
                "list_schemas",
                "list_tables",
                "describe_table",
                "read_query",
                "append_insight",
            },
        ),
    ],
)
async def test_server_main_tool_registration_and_exclusions(
    monkeypatch: pytest.MonkeyPatch,
    allow_write: bool,
    excluded: list[str],
    expected_tools: set[str],
) -> None:
    db = MagicMock(spec=SnowflakeDB)
    db.execute_query = AsyncMock(return_value=([{"N": 1}], "data-id"))
    db.execute_bounded_query = AsyncMock()
    db.start_init_connection.side_effect = lambda: asyncio.create_task(asyncio.sleep(0))
    server_factory = MagicMock(side_effect=_FakeServer)

    @asynccontextmanager
    async def _fake_stdio_server() -> AsyncGenerator[tuple[str, str]]:
        yield ("read", "write")

    monkeypatch.setattr("mcp_snowflake_server.server.SnowflakeDB", lambda _: db)
    monkeypatch.setattr("mcp_snowflake_server.server.Server", server_factory)
    monkeypatch.setattr(
        "mcp_snowflake_server.server.mcp.server.stdio.stdio_server", _fake_stdio_server
    )
    monkeypatch.setattr("mcp_snowflake_server.server.importlib.metadata.version", lambda _: "0.0.0")

    await server_main(allow_write=allow_write, exclude_tools=excluded)

    db.start_init_connection.assert_called_once()
    assert server_factory.call_args is not None
    handlers = server_factory.call_args.kwargs
    list_tools = handlers["on_list_tools"]
    call_tool = handlers["on_call_tool"]
    tools = await list_tools(MagicMock(), None)
    assert {tool.name for tool in tools.tools} == expected_tools

    for name in excluded:
        result = await call_tool(
            MagicMock(), types.CallToolRequestParams(name=name, arguments={"query": "SELECT 1"})
        )
        assert not result.is_error
        assert _text(cast(_Response, result.content[0])) == (
            f"Tool {name} is excluded from this data connection"
        )
    db.execute_query.assert_not_called()

    if not allow_write:
        for query in _FILE_TRANSFER_QUERIES:
            result = await call_tool(
                MagicMock(),
                types.CallToolRequestParams(name="read_query", arguments={"query": query}),
            )
            assert result.is_error
            assert "single SELECT" in _text(cast(_Response, result.content[0]))
            db.execute_bounded_query.assert_not_called()

    for name, query in (
        ("write_query", "INSERT INTO t VALUES (1)"),
        ("create_table", "CREATE TABLE t (id INT)"),
    ):
        if name in excluded:
            continue
        db.execute_query.reset_mock()
        result = await call_tool(
            MagicMock(), types.CallToolRequestParams(name=name, arguments={"query": query})
        )
        if name in expected_tools:
            assert not result.is_error
            if name == "create_table":
                assert "Table created successfully. data_id = data-id" == _text(
                    cast(_Response, result.content[0])
                )
            else:
                assert "'N': 1" in _text(cast(_Response, result.content[0]))
            db.execute_query.assert_awaited_once_with(query)
        else:
            assert result.is_error
            assert f"Unknown tool: {name}" in _text(cast(_Response, result.content[0]))
            db.execute_query.assert_not_called()


# ── package metadata lookup ────────────────────────────────────────────────────


def test_package_metadata_name_matches_pyproject() -> None:
    """Ensure the distribution name used in importlib.metadata.version() matches pyproject.toml.

    This guards against renames of the package that would cause a
    PackageNotFoundError at runtime.
    """
    pyproject_path = pathlib.Path(__file__).parent.parent / "pyproject.toml"
    with pyproject_path.open("rb") as f:
        pyproject = tomllib.load(f)

    dist_name: str = pyproject["project"]["name"]

    # Should not raise PackageNotFoundError
    version = importlib.metadata.version(dist_name)
    assert version, f"Expected a non-empty version for distribution '{dist_name}'"


def test_server_uses_correct_package_name_for_metadata() -> None:
    """Static check: the name passed to importlib.metadata.version() in server.py
    must match the distribution name declared in pyproject.toml.

    This test does not require the package to be installed and catches
    copy-paste or rename mistakes before runtime.
    """
    pyproject_path = pathlib.Path(__file__).parent.parent / "pyproject.toml"
    with pyproject_path.open("rb") as f:
        pyproject = tomllib.load(f)
    dist_name: str = pyproject["project"]["name"]

    server_path = (
        pathlib.Path(__file__).parent.parent / "src" / "mcp_snowflake_server" / "server.py"
    )
    server_source = server_path.read_text()

    # The source must contain a version() call with the exact distribution name
    assert f'importlib.metadata.version("{dist_name}")' in server_source, (
        f'server.py does not call importlib.metadata.version("{dist_name}"). '
        f'Ensure the distribution name matches pyproject.toml (name = "{dist_name}").'
    )
