import asyncio
import logging
import time
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from mcp_snowflake_server.db_client import SnowflakeDB, _validate_identifier
from mcp_snowflake_server.serialization import to_json


# ── _validate_identifier (pure, no session) ──────────────────────────────────


@pytest.mark.parametrize(
    "name,expected",
    [
        ("mydb", "MYDB"),
        ("MY_SCHEMA", "MY_SCHEMA"),
        ("table_1", "TABLE_1"),
        ("_private", "_PRIVATE"),
    ],
)
def test_validate_identifier_valid(name: str, expected: str) -> None:
    assert _validate_identifier(name, "test") == expected


@pytest.mark.parametrize("bad", ["", "1abc", "a-b", "a;b", "a b", "a.b", "drop--", "a'b"])
def test_validate_identifier_invalid(bad: str) -> None:
    with pytest.raises(ValueError, match="Invalid Snowflake identifier"):
        _validate_identifier(bad, "test")


# ── execute_query ─────────────────────────────────────────────────────────────


async def test_execute_query_returns_rows(
    fake_db: SnowflakeDB, patched_sql: dict, snowpark_session: object
) -> None:
    patched_sql["SELECT 1"] = lambda s: s.create_dataframe([[1]], schema=["VALUE"])
    rows, data_id = await fake_db.execute_query("SELECT 1")
    assert rows == [{"VALUE": 1}]
    assert len(data_id) == 36  # noqa: PLR2004  # UUID length


async def test_execute_query_multi_rows(
    fake_db: SnowflakeDB, patched_sql: dict, snowpark_session: object
) -> None:
    patched_sql["DATABASES"] = lambda s: s.create_dataframe(
        [["DB1"], ["DB2"]], schema=["DATABASE_NAME"]
    )
    rows, data_id = await fake_db.execute_query(
        "SELECT DATABASE_NAME FROM INFORMATION_SCHEMA.DATABASES"
    )
    assert len(rows) == 2  # noqa: PLR2004
    assert rows[0]["DATABASE_NAME"] == "DB1"


@pytest.mark.parametrize("failure_at", ["sql", "to_pandas"])
async def test_execute_query_logs_and_reraises_original_error(
    failure_at: str, caplog: pytest.LogCaptureFixture
) -> None:
    db = SnowflakeDB({})
    session = MagicMock()
    db.session = session
    db.auth_time = time.time()
    error = RuntimeError("query failed")
    if failure_at == "sql":
        session.sql.side_effect = error
    else:
        session.sql.return_value.to_pandas.side_effect = error

    with caplog.at_level(logging.ERROR, logger="mcp_snowflake_server"):
        with pytest.raises(RuntimeError) as exc_info:
            await db.execute_query("SELECT 1")

    assert exc_info.value is error
    session.sql.assert_called_once_with("SELECT 1")
    assert any(
        record.levelno == logging.ERROR
        and record.message == 'Database error executing "SELECT 1": query failed'
        for record in caplog.records
    )


@pytest.mark.parametrize("query", ["SELECT N FROM t;", "SELECT N FROM t ORDER BY N DESC"])
async def test_execute_bounded_query_preserves_sql_and_row_order(query: str) -> None:
    db = SnowflakeDB({})
    session = MagicMock()
    db.session = session
    db.auth_time = time.time()
    frame = session.sql.return_value
    frame.to_pandas_batches.return_value = iter([pd.DataFrame({"N": [3, 2, 1]})])

    result = await db.execute_bounded_query(query, max_rows=2)

    session.sql.assert_called_once_with(query)
    frame.limit.assert_not_called()
    assert result.rows == [{"N": 3}, {"N": 2}]
    assert result.notice is not None
    assert "max_rows=2" in result.notice


async def test_execute_bounded_query_skips_size_serialization_when_unlimited(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = SnowflakeDB({})
    session = MagicMock()
    db.session = session
    db.auth_time = time.time()
    session.sql.return_value.to_pandas_batches.return_value = iter([pd.DataFrame({"N": [1]})])
    to_json = MagicMock()
    monkeypatch.setattr("mcp_snowflake_server.db_client.to_json", to_json)

    result = await db.execute_bounded_query("SELECT 1")

    assert result.rows == [{"N": 1}]
    assert result.notice is None
    to_json.assert_not_called()


@pytest.mark.parametrize("count", [0, 1, 2])
async def test_execute_bounded_query_exact_row_limit_is_not_truncated(count: int) -> None:
    db = SnowflakeDB({})
    session = MagicMock()
    db.session = session
    db.auth_time = time.time()
    session.sql.return_value.to_pandas_batches.return_value = iter(
        [pd.DataFrame({"N": list(range(count))})]
    )

    result = await db.execute_bounded_query("SELECT N FROM t", max_rows=2)

    assert result.rows == [{"N": i} for i in range(count)]
    assert result.notice is None


async def test_execute_bounded_query_exact_byte_budget_and_next_row() -> None:
    db = SnowflakeDB({})
    session = MagicMock()
    db.session = session
    db.auth_time = time.time()
    session.sql.return_value.to_pandas_batches.return_value = iter(
        [pd.DataFrame({"N": [1]}), pd.DataFrame({"N": [2]})]
    )
    budget = len(to_json({"N": 1}))

    result = await db.execute_bounded_query("SELECT N FROM t", max_bytes=budget)

    assert result.rows == [{"N": 1}]
    assert result.notice is not None
    assert f"byte budget={budget}" in result.notice


@pytest.mark.parametrize("failure_at", ["sql", "to_pandas_batches"])
async def test_execute_bounded_query_logs_and_reraises_original_error(
    failure_at: str, caplog: pytest.LogCaptureFixture
) -> None:
    db = SnowflakeDB({})
    session = MagicMock()
    db.session = session
    db.auth_time = time.time()
    error = RuntimeError("query failed")
    if failure_at == "sql":
        session.sql.side_effect = error
    else:
        session.sql.return_value.to_pandas_batches.side_effect = error

    with caplog.at_level(logging.ERROR, logger="mcp_snowflake_server"):
        with pytest.raises(RuntimeError) as exc_info:
            await db.execute_bounded_query("SELECT 1")

    assert exc_info.value is error
    session.sql.assert_called_once_with("SELECT 1")
    assert any(
        record.levelno == logging.ERROR
        and record.message == 'Database error executing "SELECT 1": query failed'
        for record in caplog.records
    )


async def test_execute_query_reauth_on_expiry(
    patched_sql: dict, snowpark_session: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Expired auth_time causes _init_database to be called."""
    db = SnowflakeDB({})
    db.session = snowpark_session
    db.auth_time = 0.0  # force expiry

    patched_sql["SELECT 42"] = lambda s: s.create_dataframe([[42]], schema=["N"])

    init_called: list[bool] = []

    async def fake_init(self: SnowflakeDB) -> None:
        init_called.append(True)
        self.session = snowpark_session
        self.auth_time = time.time()

    monkeypatch.setattr(SnowflakeDB, "_init_database", fake_init)
    rows, _ = await db.execute_query("SELECT 42")
    assert init_called


# ── _init_database ────────────────────────────────────────────────────────────


async def test_init_database_sets_session(
    snowpark_session: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """_init_database should set self.session and auth_time when builder.configs().create() is mocked."""
    db = SnowflakeDB({"warehouse": "MY_WH"})

    sql_calls: list[str] = []

    def capture_sql(q: str) -> MagicMock:
        sql_calls.append(q)
        return MagicMock()

    monkeypatch.setattr(snowpark_session, "sql", capture_sql)

    mock_builder = MagicMock()
    mock_builder.configs.return_value = mock_builder
    mock_builder.create.return_value = snowpark_session

    with patch("mcp_snowflake_server.db_client.Session") as mock_session_cls:
        mock_session_cls.builder = mock_builder
        await db._init_database()

    assert db.session is not None
    assert db.auth_time > 0
    assert any("MY_WH" in c for c in sql_calls)


async def test_init_database_without_warehouse() -> None:
    db = SnowflakeDB({})
    mock_builder = MagicMock()
    mock_builder.configs.return_value = mock_builder
    mock_session = mock_builder.create.return_value

    with patch("mcp_snowflake_server.db_client.Session") as mock_session_cls:
        mock_session_cls.builder = mock_builder
        await db._init_database()

    mock_builder.configs.assert_called_once_with({})
    mock_session.sql.assert_not_called()
    assert db.session is mock_session
    assert db.auth_time > 0


async def test_init_database_non_string_warehouse_raises() -> None:
    db = SnowflakeDB({"warehouse": 123})
    with pytest.raises(ValueError, match="Failed to connect"):
        with patch("mcp_snowflake_server.db_client.Session") as mock_session_cls:
            mock_builder = MagicMock()
            mock_builder.configs.return_value = mock_builder
            mock_session = MagicMock()
            mock_builder.create.return_value = mock_session
            mock_session_cls.builder = mock_builder
            await db._init_database()


# ── get_memo / add_insight ────────────────────────────────────────────────────


def test_get_memo_empty() -> None:
    db = SnowflakeDB({})
    assert "No data insights" in db.get_memo()


def test_add_and_get_memo() -> None:
    db = SnowflakeDB({})
    db.add_insight("Table X has 100 rows")
    memo = db.get_memo()
    assert "Table X has 100 rows" in memo


async def test_start_init_connection_sets_task(monkeypatch: pytest.MonkeyPatch) -> None:
    db = SnowflakeDB({})

    async def fake_init(self: SnowflakeDB) -> None:
        self.auth_time = time.time()

    monkeypatch.setattr(SnowflakeDB, "_init_database", fake_init)
    task = db.start_init_connection()
    await task
    assert db.init_task is task


async def test_execute_query_waits_for_pending_init_task(
    patched_sql: dict, snowpark_session: object
) -> None:
    db = SnowflakeDB({})
    db.session = snowpark_session

    done: list[bool] = []

    async def wait_then_mark() -> None:
        await asyncio.sleep(0)
        done.append(True)

    db.init_task = asyncio.create_task(wait_then_mark())
    patched_sql["SELECT 9"] = lambda s: s.create_dataframe([[9]], schema=["N"])

    rows, _ = await db.execute_query("SELECT 9")
    assert done
    assert rows == [{"N": 9}]


def test_get_memo_multiple_insights_has_summary() -> None:
    db = SnowflakeDB({})
    db.add_insight("A")
    db.add_insight("B")
    memo = db.get_memo()
    assert "A" in memo
    assert "B" in memo
    assert "Summary:" in memo
