import asyncio
import contextlib
import logging
import re
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import date, datetime, time as time_
from decimal import Decimal
from typing import Any, cast

from snowflake.connector import aio as sf_aio
from snowflake.connector.aio import DictCursor, SnowflakeConnection
from snowflake.connector.errors import ReauthenticationRequest

from .serialization import to_json


# Type alias for values returned by Snowflake query results via DictCursor:
#   BOOLEAN            → bool
#   INTEGER / NUMBER   → int | Decimal
#   FLOAT / DOUBLE     → float
#   VARCHAR / TEXT     → str
#   DATE               → date
#   TIMESTAMP_*        → datetime
#   TIME               → datetime.time
#   BINARY             → bytes | bytearray
#   VARIANT / OBJECT / ARRAY → str  (JSON-encoded; parse with json.loads if needed)
#   NULL               → None
type SnowflakeValue = (
    str | int | float | bool | Decimal | date | datetime | time_ | bytes | bytearray | None
)
type ConnectionConfig = dict[str, Any]


@dataclass
class QueryResult:
    rows: list[dict[str, SnowflakeValue]]
    data_id: str
    notice: str | None = None


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")

# Session/token expiry codes returned by Snowflake (390110-390115).
_SESSION_LOST_CODES = frozenset({390110, 390111, 390112, 390113, 390114, 390115})

_CLOSE_TIMEOUT_S = 10
_FETCH_BATCH_SIZE = 1000


def _validate_identifier(name: str, label: str) -> str:
    """Validate and uppercase a Snowflake SQL identifier to prevent injection."""
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid Snowflake identifier for {label}: {name!r}")
    return name.upper()


logger = logging.getLogger("mcp_snowflake_server")


class SnowflakeDB:
    def __init__(self, connection_config: ConnectionConfig) -> None:
        # Heartbeat keeps the login valid while idle, so writes don't fail after a long pause.
        self.connection_config = {
            "client_session_keep_alive": True,
            # Silences the connector FutureWarning; always log out on close.
            "enable_server_session_keep_alive_auto_detection": False,
            **connection_config,
        }
        self.connection: SnowflakeConnection | None = None
        self._connection_expired = False
        self._closed = False
        self.insights: list[str] = []
        self.init_task: asyncio.Task[None] | None = None  # To store the task reference
        self._connect_lock = asyncio.Lock()

    async def _init_database(self) -> None:
        """Initialize connection to the Snowflake database"""
        try:
            # shortcut: a startup connect cancelled at shutdown leaks its session until exit; add cleanup if that matters.
            conn = await sf_aio.connect(**self.connection_config)
        except Exception as e:
            raise ValueError(f"Failed to connect to Snowflake database: {e}")
        if self._closed:
            await self._close_session(conn)
            return
        old_conn = self.connection
        self.connection = conn
        self._connection_expired = False
        if old_conn is not None:
            try:
                # Bounded so a stalled close can't hold _connect_lock indefinitely.
                await asyncio.wait_for(old_conn.close(), _CLOSE_TIMEOUT_S)
            except TimeoutError:
                logger.warning("Timed out closing old Snowflake session; continuing")
            except Exception as e:
                logger.warning(f"Failed to close Snowflake session: {e}")

    async def aclose(self) -> None:
        self._closed = True
        if self.init_task and not self.init_task.done():
            self.init_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self.init_task
        if self.connection is None:
            return
        conn = self.connection
        self.connection = None
        self._connection_expired = False
        await self._close_session(conn)

    @staticmethod
    async def _close_session(conn: SnowflakeConnection) -> None:
        try:
            await asyncio.wait_for(conn.close(), _CLOSE_TIMEOUT_S)
        except TimeoutError:
            logger.warning("Timed out closing Snowflake session; continuing")
        except Exception as e:
            logger.warning(f"Failed to close Snowflake session: {e}")

    def start_init_connection(self) -> asyncio.Task[None]:
        """Start database initialization in the background"""
        if self._closed:
            raise RuntimeError("SnowflakeDB is closed")
        self.init_task = asyncio.create_task(self._init_database())
        return self.init_task

    async def _ensure_session(self) -> None:
        if self._closed:
            raise RuntimeError("SnowflakeDB is closed")
        # If init_task exists and isn't done, wait for it to complete
        if self.init_task and not self.init_task.done():
            await asyncio.shield(self.init_task)
        # The connector renews session tokens itself; rebuild only a dead connection.
        else:
            # Lock so concurrent callers reconnect once and never close each other's new connection.
            async with self._connect_lock:
                if self._closed:
                    raise RuntimeError("SnowflakeDB is closed")
                if self.connection is None or self._session_is_dead():
                    # Shielded: a cancelled caller must not orphan a half-open connection (no __del__).
                    self.init_task = asyncio.create_task(self._init_database())
                    await asyncio.shield(self.init_task)
        if self._closed:
            raise RuntimeError("SnowflakeDB is closed")

    def _session_is_dead(self) -> bool:
        assert self.connection is not None
        return bool(
            self._connection_expired or self.connection.is_closed() or self.connection.expired
        )

    async def _run[T](
        self, query: str, run: Callable[[SnowflakeConnection], Awaitable[T]], retry: bool
    ) -> T:
        await self._ensure_session()
        logger.debug(f"Executing query: {query}")
        conn = self.connection
        assert conn is not None
        try:
            return await run(conn)
        except Exception as e:
            # Session-loss errors can leave an open connection with `expired` unset.
            session_lost = (
                isinstance(e, ReauthenticationRequest)
                or getattr(e, "errno", None) in _SESSION_LOST_CODES
                or conn.expired
            )
            if session_lost and self.connection is conn:
                self._connection_expired = True
            replaced = self.connection is not None and self.connection is not conn
            # The query may already run server-side when expiry hits during polling; never retry writes.
            if retry and (session_lost or replaced or self._connection_expired):
                logger.warning("Snowflake session expired; reconnecting and retrying once")
                try:
                    return await self._run(query, run, retry=False)
                except Exception as retry_error:
                    logger.error(f'Database error retrying "{query}": {retry_error}')
                    raise
            logger.error(f'Database error executing "{query}": {e}')
            raise

    async def execute_bounded_query(
        self,
        query: str,
        *,
        max_rows: int | None = None,
        max_bytes: int | None = None,
    ) -> QueryResult:
        """Stream a SELECT, stopping at max_rows rows or max_bytes of serialized JSON."""

        async def run(conn: SnowflakeConnection) -> QueryResult:
            rows: list[dict[str, SnowflakeValue]] = []
            size = 0
            notice: str | None = None
            async with conn.cursor(DictCursor) as cur:
                await cur.execute(query)
                while batch := await cur.fetchmany(
                    min(_FETCH_BATCH_SIZE, max_rows - len(rows) + 1)
                    if max_rows is not None
                    else _FETCH_BATCH_SIZE
                ):
                    for row in cast(list[dict[str, SnowflakeValue]], batch):
                        if max_rows is not None and len(rows) >= max_rows:
                            notice = f"Result truncated at {len(rows)} rows (max_rows={max_rows})"
                            break
                        if max_bytes is not None:
                            row_size = len(to_json(row))
                            if size + row_size > max_bytes:
                                notice = (
                                    f"Result truncated at {len(rows)} rows / {size} bytes "
                                    f"(next row is {row_size} bytes, byte budget={max_bytes})"
                                )
                                break
                            size += row_size
                        rows.append(row)
                    if notice:
                        break

            if notice:
                notice += "; more rows exist. Narrow the query (LIMIT, WHERE, fewer columns)."
                logger.warning(notice)
            return QueryResult(rows=rows, data_id=str(uuid.uuid4()), notice=notice)

        return await self._run(query, run, retry=True)

    async def execute_query(self, query: str) -> tuple[list[dict[str, SnowflakeValue]], str]:
        """Execute a SQL query and return results as a list of dictionaries"""

        async def run(conn: SnowflakeConnection) -> tuple[list[dict[str, SnowflakeValue]], str]:
            async with conn.cursor(DictCursor) as cur:
                await cur.execute(query)
                rows = cast(list[dict[str, SnowflakeValue]], await cur.fetchall())
            return rows, str(uuid.uuid4())

        return await self._run(query, run, retry=False)

    def add_insight(self, insight: str) -> None:
        """Add a new insight to the collection"""
        self.insights.append(insight)

    def get_memo(self) -> str:
        """Generate a formatted memo from collected insights"""
        if not self.insights:
            return "No data insights have been discovered yet."

        memo = "📊 Data Intelligence Memo 📊\n\n"
        memo += "Key Insights Discovered:\n\n"
        memo += "\n".join(f"- {insight}" for insight in self.insights)

        if len(self.insights) > 1:
            memo += f"\n\nSummary:\nAnalysis has revealed {len(self.insights)} key data insights that suggest opportunities for strategic optimization and growth."

        return memo
