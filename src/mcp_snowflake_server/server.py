import asyncio
import importlib.metadata
import json
import logging
import os
from collections.abc import Awaitable, Callable
from datetime import datetime
from functools import wraps
from typing import Any, cast

import jsonschema.validators
import mcp.server.stdio
from mcp import MCPError, types
from mcp.server import Server, ServerRequestContext
from pydantic import BaseModel, PrivateAttr

from .db_client import ConnectionConfig, QueryResult, SnowflakeDB, _validate_identifier
from .serialization import to_json, to_yaml
from .write_detector import SQLWriteDetector


type ResponseType = types.TextContent | types.ImageContent | types.EmbeddedResource

# Constant for fully qualified table name parts (database.schema.table)
FULLY_QUALIFIED_NAME_PARTS = 3

DEFAULT_MAX_RESULT_BYTES = 8 * 1024 * 1024

# SHOW silently drops rows past this count.
_SHOW_ROW_LIMIT = 10_000

logger = logging.getLogger("mcp_snowflake_server")


def handle_tool_errors[**P](
    func: Callable[P, Awaitable[list[ResponseType]]],
) -> Callable[P, Awaitable[types.CallToolResult]]:
    """Decorator to standardize tool error handling"""

    @wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> types.CallToolResult:
        try:
            return types.CallToolResult(content=list(await func(*args, **kwargs)))
        except Exception as e:
            # wrapper.__name__ is func's name via @wraps; ty rejects __name__ on a Callable.
            logger.exception("Error in %s", wrapper.__name__)
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=f"Error: {str(e)}")],
                is_error=True,
            )

    return wrapper


class Tool(BaseModel):
    name: str
    description: str
    input_schema: dict[str, object]
    handler: Callable[..., Awaitable[list[ResponseType]]]
    tags: list[str] = []
    _validator: Any = PrivateAttr(default=None)

    def validate_arguments(self, arguments: dict[str, str] | None) -> None:
        if self._validator is None:
            validator_cls = jsonschema.validators.validator_for(self.input_schema)
            validator_cls.check_schema(self.input_schema)
            self._validator = validator_cls(self.input_schema)
        self._validator.validate(arguments or {})


async def _fetch_data(
    db: SnowflakeDB,
    query: str,
    *,
    exclude_json_results: bool,
    max_rows: int | None,
    max_result_bytes: int | None,
) -> QueryResult:
    max_bytes = max_result_bytes
    # YAML text + embedded JSON both carry the rows
    if max_bytes is not None and not exclude_json_results:
        max_bytes //= 2
    return await db.execute_bounded_query(query, max_rows=max_rows, max_bytes=max_bytes)


def _show_notice(result: QueryResult) -> str | None:
    if result.notice or len(result.rows) < _SHOW_ROW_LIMIT:
        return result.notice
    return f"SHOW returns at most {_SHOW_ROW_LIMIT} rows; more may exist and are not listed."


def _data_response(
    output: dict[str, object], notice: str | None, exclude_json_results: bool
) -> list[ResponseType]:
    if notice:
        output = {"truncated": True, "notice": notice, **output}
    results: list[ResponseType] = [types.TextContent(type="text", text=to_yaml(output))]
    if not exclude_json_results:
        results.append(
            types.EmbeddedResource(
                type="resource",
                resource=types.TextResourceContents(
                    uri=f"data://{output['data_id']}",
                    text=to_json(output),
                    mime_type="application/json",
                ),
            )
        )
    return results


# Tool handlers
async def handle_list_databases(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    *_: object,
    exclusion_config: dict[str, list[str]] | None = None,
    exclude_json_results: bool = False,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> list[ResponseType]:
    query = (
        f'SHOW TERSE DATABASES LIMIT {_SHOW_ROW_LIMIT} ->> SELECT "name" AS DATABASE_NAME FROM $1'
    )
    result = await _fetch_data(
        db,
        query,
        exclude_json_results=exclude_json_results,
        max_rows=max_rows,
        max_result_bytes=max_result_bytes,
    )
    data, data_id = result.rows, result.data_id

    # Filter out excluded databases
    if exclusion_config and "databases" in exclusion_config and exclusion_config["databases"]:
        filtered_data = []
        for item in data:
            db_name = str(item.get("DATABASE_NAME", ""))
            exclude = False
            for pattern in exclusion_config["databases"]:
                if pattern.lower() in db_name.lower():
                    exclude = True
                    break
            if not exclude:
                filtered_data.append(item)
        data = filtered_data

    output: dict[str, object] = {
        "type": "data",
        "data_id": data_id,
        "data": data,
    }
    return _data_response(output, _show_notice(result), exclude_json_results)


async def handle_list_schemas(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    *_: object,
    exclusion_config: dict[str, list[str]] | None = None,
    exclude_json_results: bool = False,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> list[ResponseType]:
    if not arguments or "database" not in arguments:
        raise ValueError("Missing required 'database' parameter")

    database = _validate_identifier(arguments["database"], "database")
    query = (
        f'SHOW TERSE SCHEMAS IN DATABASE "{database}" LIMIT {_SHOW_ROW_LIMIT}'
        ' ->> SELECT "name" AS SCHEMA_NAME FROM $1'
    )
    result = await _fetch_data(
        db,
        query,
        exclude_json_results=exclude_json_results,
        max_rows=max_rows,
        max_result_bytes=max_result_bytes,
    )
    data, data_id = result.rows, result.data_id

    # Filter out excluded schemas
    if exclusion_config and "schemas" in exclusion_config and exclusion_config["schemas"]:
        filtered_data = []
        for item in data:
            schema_name = str(item.get("SCHEMA_NAME", ""))
            exclude = False
            for pattern in exclusion_config["schemas"]:
                if pattern.lower() in schema_name.lower():
                    exclude = True
                    break
            if not exclude:
                filtered_data.append(item)
        data = filtered_data

    output: dict[str, object] = {
        "type": "data",
        "data_id": data_id,
        "database": database,
        "data": data,
    }
    return _data_response(output, _show_notice(result), exclude_json_results)


async def handle_list_tables(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    *_: object,
    exclusion_config: dict[str, list[str]] | None = None,
    exclude_json_results: bool = False,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> list[ResponseType]:
    if not arguments or "database" not in arguments or "schema" not in arguments:
        raise ValueError("Missing required 'database' and 'schema' parameters")

    database = _validate_identifier(arguments["database"], "database")
    schema = _validate_identifier(arguments["schema"], "schema")

    # SHOW OBJECTS includes both tables and views, matching INFORMATION_SCHEMA.TABLES.
    query = f"""SHOW OBJECTS IN SCHEMA "{database}"."{schema}"
        ->> SELECT "database_name" AS TABLE_CATALOG, "schema_name" AS TABLE_SCHEMA,
            "name" AS TABLE_NAME, NULLIF("comment", '') AS COMMENT FROM $1"""
    result = await _fetch_data(
        db,
        query,
        exclude_json_results=exclude_json_results,
        max_rows=max_rows,
        max_result_bytes=max_result_bytes,
    )
    data, data_id = result.rows, result.data_id

    # Filter out excluded tables
    if exclusion_config and "tables" in exclusion_config and exclusion_config["tables"]:
        filtered_data = []
        for item in data:
            table_name = str(item.get("TABLE_NAME", ""))
            exclude = False
            for pattern in exclusion_config["tables"]:
                if pattern.lower() in table_name.lower():
                    exclude = True
                    break
            if not exclude:
                filtered_data.append(item)
        data = filtered_data

    output: dict[str, object] = {
        "type": "data",
        "data_id": data_id,
        "database": database,
        "schema": schema,
        "data": data,
    }
    return _data_response(output, _show_notice(result), exclude_json_results)


async def handle_describe_table(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    *_: object,
    exclude_json_results: bool = False,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> list[ResponseType]:
    if not arguments or "table_name" not in arguments:
        raise ValueError("Missing table_name argument")

    table_spec = arguments["table_name"]
    split_identifier = table_spec.split(".")

    # Parse the fully qualified table name
    if len(split_identifier) < FULLY_QUALIFIED_NAME_PARTS:
        raise ValueError("Table name must be fully qualified as 'database.schema.table'")

    database_name = _validate_identifier(split_identifier[0], "database")
    schema_name = _validate_identifier(split_identifier[1], "schema")
    table_name = _validate_identifier(split_identifier[2], "table")

    # Quoted so reserved words (e.g. SELECT) parse; DATA_TYPE matches INFORMATION_SCHEMA (NUMBER, TEXT).
    query = f"""DESCRIBE TABLE "{database_name}"."{schema_name}"."{table_name}"
        ->> SELECT "name" AS COLUMN_NAME, "default" AS COLUMN_DEFAULT,
            IFF("null?" = 'Y', 'YES', 'NO') AS IS_NULLABLE,
            IFF(SPLIT_PART("type", '(', 1) = 'VARCHAR', 'TEXT', SPLIT_PART("type", '(', 1))
                AS DATA_TYPE,
            NULLIF("comment", '') AS COMMENT FROM $1"""
    result = await _fetch_data(
        db,
        query,
        exclude_json_results=exclude_json_results,
        max_rows=max_rows,
        max_result_bytes=max_result_bytes,
    )

    output: dict[str, object] = {
        "type": "data",
        "data_id": result.data_id,
        "database": database_name,
        "schema": schema_name,
        "table": table_name,
        "data": result.rows,
    }
    return _data_response(output, result.notice, exclude_json_results)


async def handle_read_query(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    write_detector: SQLWriteDetector,
    *_: object,
    exclude_json_results: bool = False,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> list[ResponseType]:
    if not arguments or "query" not in arguments:
        raise ValueError("Missing query argument")

    rejection = write_detector.read_query_rejection(arguments["query"])
    if rejection is not None:
        raise ValueError(f"Calls to read_query {rejection}")

    result = await _fetch_data(
        db,
        arguments["query"],
        exclude_json_results=exclude_json_results,
        max_rows=max_rows,
        max_result_bytes=max_result_bytes,
    )

    output: dict[str, object] = {
        "type": "data",
        "data_id": result.data_id,
        "data": result.rows,
    }
    return _data_response(output, result.notice, exclude_json_results)


async def handle_append_insight(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    _: object,
    __: object,
    ctx: ServerRequestContext,
    **___: object,
) -> list[ResponseType]:
    if not arguments or "insight" not in arguments:
        raise ValueError("Missing insight argument")

    db.add_insight(arguments["insight"])
    await ctx.session.send_resource_updated("memo://insights")
    return [types.TextContent(type="text", text="Insight added to memo")]


async def handle_write_query(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    _: object,
    allow_write: bool,
    __: object,
    **___: object,
) -> list[ResponseType]:
    if not allow_write:
        raise ValueError("Write operations are not allowed for this data connection")
    if not arguments or "query" not in arguments:
        raise ValueError("Missing query argument")
    if arguments["query"].strip().upper().startswith("SELECT"):
        raise ValueError("SELECT queries are not allowed for write_query")

    results, data_id = await db.execute_query(arguments["query"])
    return [types.TextContent(type="text", text=str(results))]


async def handle_create_table(
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    _: object,
    allow_write: bool,
    __: object,
    **___: object,
) -> list[ResponseType]:
    if not allow_write:
        raise ValueError("Write operations are not allowed for this data connection")
    if not arguments or "query" not in arguments:
        raise ValueError("Missing query argument")
    if not arguments["query"].strip().upper().startswith("CREATE TABLE"):
        raise ValueError("Only CREATE TABLE statements are allowed")

    results, data_id = await db.execute_query(arguments["query"])
    return [types.TextContent(type="text", text=f"Table created successfully. data_id = {data_id}")]


async def prefetch_tables(db: SnowflakeDB, credentials: ConnectionConfig) -> dict[str, object]:
    """Prefetch table and column information"""
    try:
        logger.info("Prefetching table descriptions")
        db_name = _validate_identifier(str(credentials["database"]), "database")
        schema_name = _validate_identifier(str(credentials["schema"]), "schema")
        # INFORMATION_SCHEMA for both: SHOW OBJECTS caps at 10k rows and would orphan column rows.
        queries = [
            asyncio.ensure_future(
                db.execute_query(
                    f"""SELECT table_name, comment
                        FROM "{db_name}".information_schema.tables
                        WHERE table_schema = '{schema_name}'"""
                )
            ),
            asyncio.ensure_future(
                db.execute_query(
                    f"""SELECT table_name, column_name, data_type, comment
                        FROM "{db_name}".information_schema.columns
                        WHERE table_schema = '{schema_name}'"""
                )
            ),
        ]
        try:
            (table_results, _), (column_results, _) = await asyncio.gather(*queries)
        except BaseException:
            # Don't let the caller close the connection while a sibling still holds a cursor.
            for task in queries:
                task.cancel()
            await asyncio.gather(*queries, return_exceptions=True)
            raise

        tables_brief: dict[str, object] = {}
        for row in table_results:
            tables_brief[str(row["TABLE_NAME"])] = cast(dict[str, object], {**row, "COLUMNS": {}})

        for row in column_results:
            # The two queries aren't one snapshot; skip columns of tables created in between.
            if (table_entry := tables_brief.get(str(row["TABLE_NAME"]))) is None:
                continue
            row_without_table_name: dict[str, object] = {
                k: v for k, v in row.items() if k != "TABLE_NAME"
            }
            columns = cast(dict[str, object], cast(dict[str, object], table_entry)["COLUMNS"])
            columns[str(row["COLUMN_NAME"])] = row_without_table_name

        return tables_brief

    except Exception as e:
        logger.error(f"Error prefetching table descriptions: {e}")
        raise


class _ISOFormatter(logging.Formatter):
    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        return (
            datetime.fromtimestamp(record.created).astimezone().isoformat(timespec="milliseconds")
        )


def _setup_logging(log_dir: str | None, log_level: str) -> None:
    formatter = _ISOFormatter("%(asctime)s [%(process)d] - %(name)s - %(levelname)s - %(message)s")
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logging.basicConfig(level=logging.INFO, handlers=[stream_handler])
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.abspath(os.path.join(log_dir, "mcp_snowflake_server.log"))
        if not any(
            isinstance(h, logging.FileHandler) and h.baseFilename == log_file
            for h in logger.handlers
        ):
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
    if log_level:
        logger.setLevel(log_level)


def _load_exclusion_from_file(config_file: str) -> dict[str, list[str]]:
    try:
        with open(config_file) as f:
            loaded: object = json.load(f)
        logger.info(f"Loaded configuration from {config_file}")
        if not isinstance(loaded, dict):
            logger.warning(f"Config file {config_file!r} is not a JSON object; ignoring")
            return {}
        raw = cast(dict[str, object], loaded).get("exclude_patterns", {})
        return cast(dict[str, list[str]], raw) if isinstance(raw, dict) else {}
    except FileNotFoundError:
        logger.debug(f"Config file not found: {config_file!r}; skipping")
        return {}
    except Exception as e:
        logger.error(f"Error loading configuration file {config_file!r}: {e}")
        return {}


def _build_exclusion_config(
    config_file: str | None, exclude_patterns: dict[str, list[str]] | None
) -> dict[str, list[str]]:
    exclusion_config = _load_exclusion_from_file(config_file) if config_file else {}

    if exclude_patterns:
        for key, patterns in exclude_patterns.items():
            exclusion_config.setdefault(key, []).extend(patterns)

    for key in ["databases", "schemas", "tables"]:
        exclusion_config.setdefault(key, [])

    return exclusion_config


def _resolve_resource(uri: str, db: SnowflakeDB, tables_info: dict[str, object]) -> str:
    if uri == "memo://insights":
        return str(db.get_memo())
    elif uri.startswith("context://table"):
        table_name = uri.rsplit("/", 1)[-1]
        if table_name in tables_info:
            return str(to_yaml(tables_info[table_name]))
        else:
            raise ValueError(f"Unknown table: {table_name}")
    else:
        raise ValueError(f"Unknown resource: {uri}")


async def _dispatch_tool_call(
    name: str,
    arguments: dict[str, str] | None,
    db: SnowflakeDB,
    allowed_tools: list[Tool],
    exclude_tools: list[str],
    *,
    exclusion_config: dict[str, list[str]],
    allow_write: bool,
    write_detector: SQLWriteDetector,
    ctx: ServerRequestContext,
    exclude_json_results: bool,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> list[ResponseType]:
    if name in exclude_tools:
        return [
            types.TextContent(
                type="text",
                text=f"Tool {name} is excluded from this data connection",
            )
        ]
    tool = next((t for t in allowed_tools if t.name == name), None)
    if not tool:
        raise ValueError(f"Unknown tool: {name}")
    # mcp v2 low-level Server no longer validates arguments against input_schema
    try:
        tool.validate_arguments(arguments)
    except jsonschema.ValidationError as e:
        raise ValueError(f"Invalid arguments: {e.message}") from e
    handler = tool.handler
    kwargs: dict[str, object] = {
        "exclude_json_results": exclude_json_results,
        "max_rows": max_rows,
        "max_result_bytes": max_result_bytes,
    }
    if name in ["list_databases", "list_schemas", "list_tables"]:
        kwargs["exclusion_config"] = exclusion_config
    return await handler(arguments, db, write_detector, allow_write, ctx, **kwargs)


def _build_server(
    db: SnowflakeDB,
    tables_info: dict[str, object],
    allowed_tools: list[Tool],
    exclude_tools: list[str],
    *,
    exclusion_config: dict[str, list[str]],
    allow_write: bool,
    write_detector: SQLWriteDetector,
    exclude_json_results: bool,
    max_rows: int | None = None,
    max_result_bytes: int | None = None,
) -> Server:
    async def handle_list_resources(
        ctx: ServerRequestContext, params: types.PaginatedRequestParams | None
    ) -> types.ListResourcesResult:
        resources = [
            types.Resource(
                uri="memo://insights",
                name="Data Insights Memo",
                description="A living document of discovered data insights",
                mime_type="text/plain",
            )
        ]
        table_brief_resources = [
            types.Resource(
                uri=f"context://table/{table_name}",
                name=f"{table_name} table",
                description=f"Description of the {table_name} table",
                mime_type="text/plain",
            )
            for table_name in tables_info.keys()
        ]
        resources += table_brief_resources
        return types.ListResourcesResult(resources=resources)

    async def handle_read_resource(
        ctx: ServerRequestContext, params: types.ReadResourceRequestParams
    ) -> types.ReadResourceResult:
        try:
            text = _resolve_resource(params.uri, db, tables_info)
        except ValueError as e:
            raise MCPError(code=types.INVALID_PARAMS, message=str(e)) from e
        return types.ReadResourceResult(
            contents=[types.TextResourceContents(uri=params.uri, text=text, mime_type="text/plain")]
        )

    async def handle_list_prompts(
        ctx: ServerRequestContext, params: types.PaginatedRequestParams | None
    ) -> types.ListPromptsResult:
        return types.ListPromptsResult(prompts=[])

    async def handle_get_prompt(
        ctx: ServerRequestContext, params: types.GetPromptRequestParams
    ) -> types.GetPromptResult:
        raise MCPError(code=types.INVALID_PARAMS, message=f"Unknown prompt: {params.name}")

    @handle_tool_errors
    async def handle_call_tool(
        ctx: ServerRequestContext, params: types.CallToolRequestParams
    ) -> list[ResponseType]:
        return await _dispatch_tool_call(
            params.name,
            params.arguments,
            db,
            allowed_tools,
            exclude_tools,
            exclusion_config=exclusion_config,
            allow_write=allow_write,
            write_detector=write_detector,
            ctx=ctx,
            exclude_json_results=exclude_json_results,
            max_rows=max_rows,
            max_result_bytes=max_result_bytes,
        )

    async def handle_list_tools(
        ctx: ServerRequestContext, params: types.PaginatedRequestParams | None
    ) -> types.ListToolsResult:
        logger.info("Listing tools")
        logger.warning(f"Allowed tools: {allowed_tools}")
        tools = [
            types.Tool(
                name=tool.name,
                description=tool.description,
                input_schema=tool.input_schema,
            )
            for tool in allowed_tools
        ]
        return types.ListToolsResult(tools=tools)

    return Server(
        "snowflake",
        version=importlib.metadata.version("mcp-snowflake-server-nsp"),
        on_list_resources=handle_list_resources,
        on_read_resource=handle_read_resource,
        on_list_prompts=handle_list_prompts,
        on_get_prompt=handle_get_prompt,
        on_call_tool=handle_call_tool,
        on_list_tools=handle_list_tools,
    )


# ruff: disable[PLR0917]
async def main(
    allow_write: bool = False,
    connection_args: ConnectionConfig | None = None,
    log_dir: str | None = None,
    prefetch: bool = False,
    log_level: str = "INFO",
    exclude_tools: list[str] | None = None,
    config_file: str = "runtime_config.json",
    exclude_patterns: dict[str, list[str]] | None = None,
    exclude_json_results: bool = False,
    max_rows: int | None = None,
    max_result_bytes: int | None = DEFAULT_MAX_RESULT_BYTES,
) -> None:
    if exclude_tools is None:
        exclude_tools = []
    _setup_logging(log_dir, log_level)

    logger.info("Starting Snowflake MCP Server")
    logger.info("Allow write operations: %s", allow_write)
    logger.info("Prefetch table descriptions: %s", prefetch)
    logger.info("Excluded tools: %s", exclude_tools)
    logger.info("Result limits: max_rows=%s, max_result_bytes=%s", max_rows, max_result_bytes)

    exclusion_config = _build_exclusion_config(config_file, exclude_patterns)
    logger.info(f"Exclusion patterns: {exclusion_config}")

    _connection_args: ConnectionConfig = connection_args if connection_args is not None else {}
    write_detector = SQLWriteDetector()

    all_tools = [
        Tool(
            name="list_databases",
            description="List all available databases in Snowflake",
            input_schema={
                "type": "object",
                "properties": {},
            },
            handler=handle_list_databases,
        ),
        Tool(
            name="list_schemas",
            description="List all schemas in a database",
            input_schema={
                "type": "object",
                "properties": {
                    "database": {
                        "type": "string",
                        "description": "Database name to list schemas from",
                    },
                },
                "required": ["database"],
            },
            handler=handle_list_schemas,
        ),
        Tool(
            name="list_tables",
            description="List all tables in a specific database and schema",
            input_schema={
                "type": "object",
                "properties": {
                    "database": {"type": "string", "description": "Database name"},
                    "schema": {"type": "string", "description": "Schema name"},
                },
                "required": ["database", "schema"],
            },
            handler=handle_list_tables,
        ),
        Tool(
            name="describe_table",
            description="Get the schema information for a specific table",
            input_schema={
                "type": "object",
                "properties": {
                    "table_name": {
                        "type": "string",
                        "description": "Fully qualified table name in the format 'database.schema.table'",
                    },
                },
                "required": ["table_name"],
            },
            handler=handle_describe_table,
        ),
        Tool(
            name="read_query",
            description=(
                "Execute a SELECT query. Large results are truncated (see `truncated`/`notice`); "
                "use LIMIT, WHERE or fewer columns."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "SELECT SQL query to execute",
                    }
                },
                "required": ["query"],
            },
            handler=handle_read_query,
        ),
        Tool(
            name="append_insight",
            description="Add a data insight to the memo",
            input_schema={
                "type": "object",
                "properties": {
                    "insight": {
                        "type": "string",
                        "description": "Data insight discovered from analysis",
                    }
                },
                "required": ["insight"],
            },
            handler=handle_append_insight,
            tags=["resource_based"],
        ),
        Tool(
            name="write_query",
            description="Execute an INSERT, UPDATE, or DELETE query on the Snowflake database",
            input_schema={
                "type": "object",
                "properties": {"query": {"type": "string", "description": "SQL query to execute"}},
                "required": ["query"],
            },
            handler=handle_write_query,
            tags=["write"],
        ),
        Tool(
            name="create_table",
            description="Create a new table in the Snowflake database",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "CREATE TABLE SQL statement",
                    }
                },
                "required": ["query"],
            },
            handler=handle_create_table,
            tags=["write"],
        ),
    ]

    exclude_tags = []
    if not allow_write:
        exclude_tags.append("write")
    allowed_tools = [
        tool
        for tool in all_tools
        if tool.name not in exclude_tools and not any(tag in exclude_tags for tag in tool.tags)
    ]

    logger.info("Allowed tools: %s", [tool.name for tool in allowed_tools])

    db = SnowflakeDB(_connection_args)
    db.start_init_connection()
    try:
        tables_info = (await prefetch_tables(db, _connection_args)) if prefetch else {}

        server = _build_server(
            db,
            tables_info,
            allowed_tools,
            exclude_tools,
            exclusion_config=exclusion_config,
            allow_write=allow_write,
            write_detector=write_detector,
            exclude_json_results=exclude_json_results,
            max_rows=max_rows,
            max_result_bytes=max_result_bytes,
        )

        # Start server
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            logger.info("Server running with stdio transport")
            await server.run(read_stream, write_stream, server.create_initialization_options())
    finally:
        await db.aclose()


# ruff: enable[PLR0917]
