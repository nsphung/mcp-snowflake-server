import asyncio
import logging
import re
import uuid
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import dataclass
from datetime import date, datetime, time as time_
from decimal import Decimal
from typing import Any, cast

import pandas as pd
from snowflake.connector import network as sf_net
from snowflake.snowpark import Session

from .serialization import to_json


# Type alias for values returned by Snowflake query results.
# Covers Snowflake SQL → Python mappings via Session.sql(...).to_pandas():
#   BOOLEAN            → bool
#   INTEGER / NUMBER   → int | Decimal
#   FLOAT / DOUBLE     → float
#   VARCHAR / TEXT     → str
#   DATE               → date
#   TIMESTAMP_*        → datetime | pd.Timestamp (pandas/Arrow path)
#   TIME               → datetime.time
#   BINARY             → bytes | bytearray
#   VARIANT / OBJECT / ARRAY → str  (JSON-encoded; parse with json.loads if needed)
#   NULL               → None
type SnowflakeValue = (
    str
    | int
    | float
    | bool
    | Decimal
    | date
    | datetime
    | time_
    | pd.Timestamp
    | bytes
    | bytearray
    | None
)  # noqa: E501
type ConnectionConfig = dict[str, Any]


@dataclass
class QueryResult:
    rows: list[dict[str, SnowflakeValue]]
    data_id: str
    notice: str | None = None


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")

_SESSION_LOST_CODES = {
    int(code)
    for code in (
        sf_net.ID_TOKEN_EXPIRED_GS_CODE,
        "390111",  # Session no longer exists; no connector constant.
        sf_net.SESSION_EXPIRED_GS_CODE,
        sf_net.MASTER_TOKEN_NOTFOUND_GS_CODE,
        sf_net.MASTER_TOKEN_EXPIRED_GS_CODE,
        sf_net.MASTER_TOKEN_INVALD_GS_CODE,
    )
}

_CLOSE_TIMEOUT_S = 10


def _validate_identifier(name: str, label: str) -> str:
    """Validate and uppercase a Snowflake SQL identifier to prevent injection."""
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid Snowflake identifier for {label}: {name!r}")
    return name.upper()


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger("mcp_snowflake_server")


class SnowflakeDB:
    def __init__(self, connection_config: ConnectionConfig) -> None:
        # Heartbeat keeps the login valid while idle, so writes don't fail after a long pause.
        self.connection_config = {"client_session_keep_alive": True, **connection_config}
        self.session: Session | None = None
        self.insights: list[str] = []
        self.init_task: asyncio.Task[None] | None = None  # To store the task reference
        self._connect_lock = asyncio.Lock()

    async def _init_database(self) -> None:
        """Initialize connection to the Snowflake database"""
        attempt: Future[Session] = Future()

        def connect() -> None:
            try:
                attempt.set_result(Session.builder.configs(self.connection_config).create())
            except Exception as e:
                attempt.set_exception(e)

        def close_cancelled_connection(attempt: Future[Session]) -> None:
            try:
                attempt.result().close()
            except Exception as e:
                logger.warning(f"Failed to clean up cancelled Snowflake connection: {e}")

        try:
            await asyncio.to_thread(connect)
            session = attempt.result()
        except asyncio.CancelledError:
            # Keep cleanup in the worker even if the event loop shuts down.
            attempt.add_done_callback(close_cancelled_connection)
            raise
        except Exception as e:
            raise ValueError(f"Failed to connect to Snowflake database: {e}")
        old_session = self.session
        self.session = session
        if old_session is not None:
            try:
                # Bounded so a stalled close can't hold _connect_lock; the thread finishes on its own.
                await asyncio.wait_for(asyncio.to_thread(old_session.close), _CLOSE_TIMEOUT_S)
            except TimeoutError:
                logger.warning("Timed out closing old Snowflake session; continuing")
            except Exception as e:
                logger.warning(f"Failed to close Snowflake session: {e}")

    def close(self) -> None:
        """Close the current session, if any."""
        if self.session is None:
            return
        try:
            self.session.close()
        except Exception as e:
            logger.warning(f"Failed to close Snowflake session: {e}")
        self.session = None

    def start_init_connection(self) -> asyncio.Task[None]:
        """Start database initialization in the background"""
        # Create a task that runs in the background
        loop = asyncio.get_event_loop()
        self.init_task = loop.create_task(self._init_database())
        return self.init_task

    async def _ensure_session(self) -> None:
        # If init_task exists and isn't done, wait for it to complete
        if self.init_task and not self.init_task.done():
            await asyncio.shield(self.init_task)
        # The connector renews session tokens itself; rebuild only a dead session.
        else:
            # Lock so concurrent callers reconnect once and never close each other's new session.
            async with self._connect_lock:
                if self.session is None or self._session_is_dead():
                    await self._init_database()

    def _session_is_dead(self) -> bool:
        assert self.session is not None
        conn = self.session.connection
        return bool(conn.is_closed() or conn.expired)

    async def _run[T](self, query: str, run: Callable[[Session], T], retry: bool) -> T:
        await self._ensure_session()
        logger.debug(f"Executing query: {query}")
        session = self.session
        assert session is not None
        try:
            return await asyncio.to_thread(run, session)
        except Exception as e:
            # Session-loss errors can leave an open connection with `expired` unset.
            code = getattr(e, "sql_error_code", None) or getattr(e, "errno", None)
            if code in _SESSION_LOST_CODES:
                session.connection.expired = True
            # The query may already run server-side when expiry hits during polling; never retry writes.
            if retry and session.connection.expired:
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

        def run(session: Session) -> QueryResult:
            df = session.sql(query)

            rows: list[dict[str, SnowflakeValue]] = []
            size = 0
            notice: str | None = None
            for batch in df.to_pandas_batches():
                for row in cast(list[dict[str, SnowflakeValue]], batch.to_dict(orient="records")):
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

        def run(session: Session) -> tuple[list[dict[str, SnowflakeValue]], str]:
            result = session.sql(query).to_pandas()
            rows = cast(list[dict[str, SnowflakeValue]], result.to_dict(orient="records"))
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
