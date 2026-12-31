import asyncio
import logging
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from snowflake.connector.errors import (
    DatabaseError,
    OperationalError,
    ProgrammingError,
    ReauthenticationRequest,
)

from mcp_snowflake_server.db_client import SnowflakeDB, _validate_identifier
from mcp_snowflake_server.serialization import to_json


def _mock_db() -> tuple[SnowflakeDB, MagicMock, MagicMock]:
    """SnowflakeDB with a live-looking async MagicMock connection and cursor."""
    db = SnowflakeDB({})
    conn = MagicMock()
    conn.is_closed.return_value = False
    conn.expired = False
    conn.close = AsyncMock()
    cur = MagicMock()
    cur.execute = AsyncMock()
    cur.fetchall = AsyncMock(return_value=[])
    cur.fetchmany = AsyncMock(return_value=[])
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=cur)
    cm.__aexit__ = AsyncMock(return_value=None)
    conn.cursor.return_value = cm
    db.connection = conn
    return db, conn, cur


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


async def test_execute_query_returns_rows(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["SELECT 1"] = lambda s: s.create_dataframe([[1]], schema=["VALUE"])
    rows, data_id = await fake_db.execute_query("SELECT 1")
    assert rows == [{"VALUE": 1}]
    assert len(data_id) == 36  # noqa: PLR2004  # UUID length


async def test_execute_query_multi_rows(fake_db: SnowflakeDB, patched_sql: dict) -> None:
    patched_sql["DATABASES"] = lambda s: s.create_dataframe(
        [["DB1"], ["DB2"]], schema=["DATABASE_NAME"]
    )
    rows, data_id = await fake_db.execute_query(
        "SELECT DATABASE_NAME FROM INFORMATION_SCHEMA.DATABASES"
    )
    assert len(rows) == 2  # noqa: PLR2004
    assert rows[0]["DATABASE_NAME"] == "DB1"


@pytest.mark.parametrize("failure_at", ["execute", "fetchall"])
async def test_execute_query_logs_and_reraises_original_error(
    failure_at: str, caplog: pytest.LogCaptureFixture
) -> None:
    db, _, cur = _mock_db()
    error = RuntimeError("query failed")
    if failure_at == "execute":
        cur.execute.side_effect = error
    else:
        cur.fetchall.side_effect = error

    with caplog.at_level(logging.ERROR, logger="mcp_snowflake_server"):
        with pytest.raises(RuntimeError) as exc_info:
            await db.execute_query("SELECT 1")

    assert exc_info.value is error
    cur.execute.assert_called_once_with("SELECT 1")
    assert any(
        record.levelno == logging.ERROR
        and record.message == 'Database error executing "SELECT 1": query failed'
        for record in caplog.records
    )


@pytest.mark.parametrize("query", ["SELECT N FROM t;", "SELECT N FROM t ORDER BY N DESC"])
async def test_execute_bounded_query_preserves_sql_and_row_order(query: str) -> None:
    db, _, cur = _mock_db()
    cur.fetchmany.side_effect = [[{"N": 3}, {"N": 2}, {"N": 1}], []]

    result = await db.execute_bounded_query(query, max_rows=2)

    cur.execute.assert_called_once_with(query)
    cur.fetchmany.assert_awaited_once_with(3)
    assert result.rows == [{"N": 3}, {"N": 2}]
    assert result.notice is not None
    assert "max_rows=2" in result.notice


async def test_execute_bounded_query_skips_size_serialization_when_unlimited(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db, _, cur = _mock_db()
    cur.fetchmany.side_effect = [[{"N": 1}], []]
    to_json = MagicMock()
    monkeypatch.setattr("mcp_snowflake_server.db_client.to_json", to_json)

    result = await db.execute_bounded_query("SELECT 1")

    assert result.rows == [{"N": 1}]
    assert result.notice is None
    to_json.assert_not_called()


@pytest.mark.parametrize("count", [0, 1, 2])
async def test_execute_bounded_query_exact_row_limit_is_not_truncated(count: int) -> None:
    db, _, cur = _mock_db()
    cur.fetchmany.side_effect = [[{"N": i} for i in range(count)], []]

    result = await db.execute_bounded_query("SELECT N FROM t", max_rows=2)

    assert result.rows == [{"N": i} for i in range(count)]
    assert result.notice is None


async def test_execute_bounded_query_exact_byte_budget_and_next_row() -> None:
    db, _, cur = _mock_db()
    cur.fetchmany.side_effect = [[{"N": 1}], [{"N": 2}], []]
    budget = len(to_json({"N": 1}))

    result = await db.execute_bounded_query("SELECT N FROM t", max_bytes=budget)

    assert result.rows == [{"N": 1}]
    assert result.notice is not None
    assert f"byte budget={budget}" in result.notice


@pytest.mark.parametrize("failure_at", ["execute", "fetchmany"])
async def test_execute_bounded_query_logs_and_reraises_original_error(
    failure_at: str, caplog: pytest.LogCaptureFixture
) -> None:
    db, _, cur = _mock_db()
    error = RuntimeError("query failed")
    if failure_at == "execute":
        cur.execute.side_effect = error
    else:
        cur.fetchmany.side_effect = error

    with caplog.at_level(logging.ERROR, logger="mcp_snowflake_server"):
        with pytest.raises(RuntimeError) as exc_info:
            await db.execute_bounded_query("SELECT 1")

    assert exc_info.value is error
    cur.execute.assert_called_once_with("SELECT 1")
    assert any(
        record.levelno == logging.ERROR
        and record.message == 'Database error executing "SELECT 1": query failed'
        for record in caplog.records
    )


@pytest.mark.parametrize("closed,expired", [(True, False), (False, True)])
async def test_dead_session_is_closed_and_replaced(closed: bool, expired: bool) -> None:
    db, old, _ = _mock_db()
    old.is_closed.return_value = closed
    old.expired = expired
    _, new, new_cur = _mock_db()
    new_cur.fetchall.return_value = [{"N": 42}]

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)):
        rows, _ = await db.execute_query("SELECT 42")

    old.close.assert_awaited_once()
    assert db.connection is new
    assert rows == [{"N": 42}]


async def test_live_session_is_reused() -> None:
    db, conn, cur = _mock_db()
    cur.fetchall.return_value = [{"N": 1}]

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock()) as connect:
        await db.execute_query("SELECT 1")
        await db.execute_query("SELECT 1")

    connect.assert_not_called()
    conn.close.assert_not_called()
    assert db.connection is conn


async def test_expired_during_query_retries_once_on_new_session() -> None:
    db, old, old_cur = _mock_db()

    async def expire(_q: str) -> None:
        old.expired = True
        raise RuntimeError("Authentication token has expired")

    old_cur.execute.side_effect = expire
    _, new, new_cur = _mock_db()
    new_cur.fetchmany.side_effect = [[{"N": 7}], []]

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)):
        result = await db.execute_bounded_query("SELECT 7")

    assert result.rows == [{"N": 7}]
    old.close.assert_awaited_once()
    new_cur.execute.assert_awaited_once_with("SELECT 7")


def _reauth_error() -> DatabaseError:
    # Bypass ReauthenticationRequest.__init__ to avoid its unconditional FutureWarning.
    error = ReauthenticationRequest.__new__(ReauthenticationRequest)
    DatabaseError.__init__(error, "Session lost")
    return error


@pytest.mark.parametrize("retry", [True, False])
@pytest.mark.parametrize(
    "error",
    [
        *(
            cls("Session lost", errno=code)
            for cls in (OperationalError, ProgrammingError)
            for code in (390110, 390111, 390112, 390113, 390114, 390115)
        ),
        _reauth_error(),
    ],
)
async def test_failed_token_renewal_marks_session_expired(
    retry: bool, error: DatabaseError
) -> None:
    db, old, old_cur = _mock_db()
    old_cur.execute.side_effect = error
    _, new, new_cur = _mock_db()
    new_cur.fetchmany.side_effect = [[{"N": 7}], []]
    new_cur.fetchall.return_value = [{"N": 7}]

    with patch(
        "mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)
    ) as connect:
        if retry:
            assert (await db.execute_bounded_query("SELECT 7")).rows == [{"N": 7}]
        else:
            with pytest.raises(type(error)) as exc_info:
                await db.execute_query("INSERT INTO t VALUES (7)")
            assert exc_info.value is error
            old_cur.execute.assert_awaited_once_with("INSERT INTO t VALUES (7)")
            connect.assert_not_called()
            rows, _ = await db.execute_query("SELECT 7")
            assert rows == [{"N": 7}]

    old.close.assert_awaited_once()
    assert db.connection is new


async def test_session_lost_during_retry_is_replaced_before_next_query() -> None:
    db, old, old_cur = _mock_db()
    old_cur.execute.side_effect = ProgrammingError("Session lost", errno=390114)
    _, failed_retry, failed_cur = _mock_db()
    error = ProgrammingError("Session lost again", errno=390113)
    failed_cur.execute.side_effect = error
    _, new, new_cur = _mock_db()
    new_cur.fetchmany.side_effect = [[{"N": 7}], []]

    with patch(
        "mcp_snowflake_server.db_client.sf_aio.connect",
        AsyncMock(side_effect=[failed_retry, new]),
    ) as connect:
        with pytest.raises(ProgrammingError) as exc_info:
            await db.execute_bounded_query("SELECT 7")
        assert exc_info.value is error
        connect.assert_awaited_once()
        assert db._connection_expired is True
        failed_cur.execute.assert_awaited_once_with("SELECT 7")

        assert (await db.execute_bounded_query("SELECT 7")).rows == [{"N": 7}]

    old.close.assert_awaited_once()
    failed_cur.execute.assert_awaited_once_with("SELECT 7")
    failed_retry.close.assert_awaited_once()
    assert db.connection is new


async def test_concurrent_expired_reads_reconnect_once_and_both_retry() -> None:
    db, old, old_cur = _mock_db()
    arrived = 0
    both_running = asyncio.Event()

    async def expire(_q: str) -> None:
        nonlocal arrived
        arrived += 1
        if arrived == 2:  # noqa: PLR2004
            both_running.set()
        await asyncio.wait_for(both_running.wait(), timeout=5)
        old.expired = True
        raise RuntimeError("Authentication token has expired")

    old_cur.execute.side_effect = expire
    _, new, new_cur = _mock_db()
    new_cur.fetchmany.side_effect = [[{"N": 7}], [], [{"N": 7}], []]

    with patch(
        "mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)
    ) as connect:
        results = await asyncio.gather(
            db.execute_bounded_query("SELECT 7"), db.execute_bounded_query("SELECT 7")
        )

    assert [r.rows for r in results] == [[{"N": 7}], [{"N": 7}]]
    connect.assert_awaited_once()
    old.close.assert_awaited_once()
    new.close.assert_not_called()


@pytest.mark.parametrize(
    "second_error",
    [
        ProgrammingError("Session lost", errno=390112),
        OperationalError("Connection is closed"),
    ],
)
async def test_session_lost_read_retries_after_other_task_reconnected(
    second_error: Exception,
) -> None:
    db, old, old_cur = _mock_db()
    both_running = asyncio.Event()
    reconnected = asyncio.Event()
    calls = 0

    # Real connector: a closed connection reports expired=False, and closing old_conn aborts siblings.
    async def lose_session(_q: str) -> None:
        nonlocal calls
        calls += 1
        if calls == 1:
            await asyncio.wait_for(both_running.wait(), timeout=5)
            raise ProgrammingError("Session lost", errno=390112)
        both_running.set()
        await asyncio.wait_for(reconnected.wait(), timeout=5)
        raise second_error

    old_cur.execute.side_effect = lose_session
    old.close.side_effect = reconnected.set
    _, new, new_cur = _mock_db()
    new_cur.fetchmany.side_effect = [[{"N": 7}], [], [{"N": 7}], []]

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)) as c:
        results = await asyncio.gather(
            db.execute_bounded_query("SELECT 7"), db.execute_bounded_query("SELECT 7")
        )

    assert [r.rows for r in results] == [[{"N": 7}], [{"N": 7}]]
    c.assert_called_once()


@pytest.mark.parametrize("failure_at", ["reconnect", "retry"])
async def test_expired_retry_failure_logs_and_reraises(
    failure_at: str, caplog: pytest.LogCaptureFixture
) -> None:
    db, old, old_cur = _mock_db()

    async def expire(_q: str) -> None:
        old.expired = True
        raise RuntimeError("Authentication token has expired")

    old_cur.execute.side_effect = expire
    _, new, new_cur = _mock_db()
    error = RuntimeError("retry failed")

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock()) as connect:
        if failure_at == "reconnect":
            connect.side_effect = error
        else:
            connect.return_value = new
            new_cur.execute.side_effect = error
        with caplog.at_level(logging.ERROR, logger="mcp_snowflake_server"):
            with pytest.raises(Exception) as exc_info:
                await db.execute_bounded_query("SELECT 7")

    assert "retry failed" in str(exc_info.value)
    assert any(
        record.levelno == logging.ERROR
        and record.message.startswith('Database error retrying "SELECT 7"')
        for record in caplog.records
    )


async def test_expired_during_write_is_not_retried() -> None:
    db, old, old_cur = _mock_db()
    error = RuntimeError("Authentication token has expired")

    async def expire(_q: str) -> None:
        old.expired = True
        raise error

    old_cur.execute.side_effect = expire

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock()) as connect:
        with pytest.raises(RuntimeError) as exc_info:
            await db.execute_query("INSERT INTO t VALUES (1)")

    assert exc_info.value is error
    connect.assert_not_called()
    old_cur.execute.assert_awaited_once()


async def test_aclose_timeout_logs_and_clears_session(
    caplog: pytest.LogCaptureFixture,
) -> None:
    db, conn, _ = _mock_db()
    release = asyncio.Event()
    conn.close.side_effect = release.wait
    try:
        with (
            patch("mcp_snowflake_server.db_client._CLOSE_TIMEOUT_S", 0.05),
            caplog.at_level(logging.WARNING, logger="mcp_snowflake_server"),
        ):
            await asyncio.wait_for(db.aclose(), timeout=2)
        assert db.connection is None
        assert "Timed out closing Snowflake session" in caplog.text
    finally:
        release.set()


async def test_close_swallows_errors_and_clears_session() -> None:
    db, conn, _ = _mock_db()
    conn.close.side_effect = RuntimeError("boom")
    await db.aclose()
    assert db.connection is None
    await db.aclose()  # no-op when already closed


async def test_aclose_cancels_inflight_reconnect_and_closes_connection() -> None:
    db, old, _ = _mock_db()
    old.expired = True
    started = asyncio.Event()
    release = asyncio.Event()

    async def slow_connect(**_kwargs: object) -> MagicMock:
        started.set()
        await release.wait()
        return MagicMock()

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", side_effect=slow_connect):
        query_task = asyncio.create_task(db.execute_query("SELECT 1"))
        await asyncio.wait_for(started.wait(), timeout=5)
        reconnect_task = db.init_task
        assert reconnect_task is not None and not reconnect_task.done()

        await db.aclose()

        assert reconnect_task.cancelled()
        assert db.connection is None
        old.close.assert_awaited_once()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(query_task, timeout=5)


async def test_aclose_blocks_queries_and_init_during_and_after_close() -> None:
    db, conn, _ = _mock_db()
    closing = asyncio.Event()
    release = asyncio.Event()

    async def slow_close() -> None:
        closing.set()
        await release.wait()

    conn.close.side_effect = slow_close

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock()) as connect:
        close_task = asyncio.create_task(db.aclose())
        await asyncio.wait_for(closing.wait(), timeout=5)

        with pytest.raises(RuntimeError, match="closed"):
            await db.execute_query("SELECT 1")
        with pytest.raises(RuntimeError, match="closed"):
            db.start_init_connection()

        release.set()
        await asyncio.wait_for(close_task, timeout=5)

        assert db.connection is None
        with pytest.raises(RuntimeError, match="closed"):
            await db.execute_query("SELECT 1")
        connect.assert_not_called()


async def test_reconnect_finishing_after_aclose_is_discarded() -> None:
    db, old, _ = _mock_db()
    old.expired = True
    _, late_conn, _ = _mock_db()
    first_started = asyncio.Event()
    second_started = asyncio.Event()
    release = asyncio.Event()

    async def connect(**_kwargs: object) -> MagicMock:
        if first_started.is_set():
            second_started.set()
            await asyncio.Future()
        first_started.set()
        await release.wait()
        return late_conn

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", side_effect=connect):
        async with db._connect_lock:
            first = asyncio.create_task(db.execute_query("SELECT 1"))
            second = asyncio.create_task(db.execute_query("SELECT 1"))
            await asyncio.sleep(0)  # Queue both waiters before either sets init_task.

        await asyncio.wait_for(first_started.wait(), timeout=5)
        first_reconnect = db.init_task
        assert first_reconnect is not None
        try:
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            await asyncio.wait_for(second_started.wait(), timeout=5)
            await db.aclose()
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(second, timeout=5)

            release.set()
            await asyncio.wait_for(first_reconnect, timeout=5)

            assert db.connection is None
            late_conn.close.assert_awaited_once()
            old.close.assert_awaited_once()
        finally:
            for task in (first, second, first_reconnect):
                if not task.done():
                    task.cancel()
            await asyncio.gather(first, second, first_reconnect, return_exceptions=True)
            await db.aclose()


async def test_aclose_while_query_waits_on_connect_lock_does_not_reconnect() -> None:
    db, _, _ = _mock_db()

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock()) as connect:
        async with db._connect_lock:
            query_task = asyncio.create_task(db.execute_query("SELECT 1"))
            await asyncio.sleep(0)  # let the query block on the lock, past the first guard
            await db.aclose()

        with pytest.raises(RuntimeError, match="closed"):
            await asyncio.wait_for(query_task, timeout=5)
        connect.assert_not_called()


# ── _init_database ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("config", [{"warehouse": "MY_WH"}, {}])
async def test_init_database_sets_session(config: dict[str, str]) -> None:
    db = SnowflakeDB(config)
    mock_conn = MagicMock()

    with patch(
        "mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=mock_conn)
    ) as connect:
        await db._init_database()

    connect.assert_awaited_once_with(
        client_session_keep_alive=True,
        enable_server_session_keep_alive_auto_detection=False,
        **config,
    )
    mock_conn.cursor.assert_not_called()
    assert db.connection is mock_conn


async def test_init_database_failure_keeps_old_session() -> None:
    db, old, _ = _mock_db()
    with patch(
        "mcp_snowflake_server.db_client.sf_aio.connect",
        AsyncMock(side_effect=RuntimeError("no")),
    ):
        with pytest.raises(ValueError, match="Failed to connect"):
            await db._init_database()
    old.close.assert_not_called()
    assert db.connection is old


async def test_init_database_keeps_new_session_when_old_close_fails(
    caplog: pytest.LogCaptureFixture,
) -> None:
    db, old, _ = _mock_db()
    old.close.side_effect = RuntimeError("close failed")
    new = MagicMock()
    with patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)):
        await db._init_database()

    assert db.connection is new
    assert "Failed to close Snowflake session: close failed" in caplog.text


async def test_stalled_old_session_close_does_not_block_reconnect(
    caplog: pytest.LogCaptureFixture,
) -> None:
    db, old, _ = _mock_db()
    old.is_closed.return_value = True
    release = asyncio.Event()
    old.close.side_effect = release.wait
    new = MagicMock()
    try:
        with (
            patch("mcp_snowflake_server.db_client.sf_aio.connect", AsyncMock(return_value=new)),
            patch("mcp_snowflake_server.db_client._CLOSE_TIMEOUT_S", 0.05),
        ):
            await asyncio.wait_for(db._ensure_session(), timeout=2)

        assert db.connection is new
        assert not db._connect_lock.locked()
        assert "Timed out closing old Snowflake session" in caplog.text
    finally:
        release.set()


@pytest.mark.parametrize("reconnect", [False, True])
async def test_cancelled_init_keeps_old_session_and_cancelled_reconnect_completes(
    reconnect: bool,
) -> None:
    db, old, _ = _mock_db()
    old.expired = True
    _, new, _ = _mock_db()
    started = asyncio.Event()
    release = asyncio.Event()

    async def slow_connect(**_kwargs: object) -> MagicMock:
        started.set()
        await release.wait()
        return new

    with patch("mcp_snowflake_server.db_client.sf_aio.connect", side_effect=slow_connect):
        task: asyncio.Task[Any] = (
            asyncio.create_task(db.execute_query("SELECT 1"))
            if reconnect
            else db.start_init_connection()
        )
        await asyncio.wait_for(started.wait(), timeout=5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=5)
        if reconnect:
            release.set()
            assert db.init_task is not None
            await asyncio.wait_for(db.init_task, timeout=5)
            assert db.connection is new
            old.close.assert_awaited_once()
        else:
            assert db.connection is old
            old.close.assert_not_called()
        await db.aclose()

    assert db.connection is None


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
        pass

    monkeypatch.setattr(SnowflakeDB, "_init_database", fake_init)
    task = db.start_init_connection()
    await task
    assert db.init_task is task


async def test_execute_query_waits_for_pending_init_task(
    fake_db: SnowflakeDB, patched_sql: dict
) -> None:
    done: list[bool] = []

    async def wait_then_mark() -> None:
        await asyncio.sleep(0)
        done.append(True)

    fake_db.init_task = asyncio.create_task(wait_then_mark())
    patched_sql["SELECT 9"] = lambda s: s.create_dataframe([[9]], schema=["N"])

    rows, _ = await fake_db.execute_query("SELECT 9")
    assert done
    assert rows == [{"N": 9}]


async def test_cancelling_query_does_not_cancel_shared_initialization() -> None:
    db, _, cur = _mock_db()
    cur.fetchall.return_value = [{"N": 1}]
    release = asyncio.Event()

    async def initialize() -> None:
        await release.wait()

    with patch.object(db, "_init_database", initialize):
        init_task = db.start_init_connection()
        first = asyncio.create_task(db.execute_query("SELECT 1"))
        second = asyncio.create_task(db.execute_query("SELECT 1"))
        try:
            await asyncio.sleep(0)
            assert not first.done() and not second.done()
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            assert not init_task.done()
            release.set()
            rows, _ = await asyncio.wait_for(second, timeout=5)
            assert rows == [{"N": 1}]
            assert not init_task.cancelled()
        finally:
            release.set()
            await asyncio.gather(init_task, first, second, return_exceptions=True)


async def test_explicit_init_cancellation_cancels_waiting_query() -> None:
    db, _, _ = _mock_db()
    release = asyncio.Event()

    async def initialize() -> None:
        await release.wait()

    with patch.object(db, "_init_database", initialize):
        init_task = db.start_init_connection()
        query = asyncio.create_task(db.execute_query("SELECT 1"))
        await asyncio.sleep(0)
        assert not query.done()
        init_task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(query, timeout=5)
        assert init_task.cancelled()


def test_get_memo_multiple_insights_has_summary() -> None:
    db = SnowflakeDB({})
    db.add_insight("A")
    db.add_insight("B")
    memo = db.get_memo()
    assert "A" in memo
    assert "B" in memo
    assert "Summary:" in memo
