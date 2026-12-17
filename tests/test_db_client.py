import asyncio
import logging
import threading
from collections.abc import Callable
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from snowflake.connector.errors import OperationalError
from snowflake.snowpark.exceptions import SnowparkSQLException

from mcp_snowflake_server.db_client import SnowflakeDB, _validate_identifier
from mcp_snowflake_server.serialization import to_json


def _mock_db() -> tuple[SnowflakeDB, MagicMock]:
    """SnowflakeDB with a live-looking MagicMock session."""
    db = SnowflakeDB({})
    session = MagicMock()
    session.connection.is_closed.return_value = False
    session.connection.expired = False
    db.session = session
    return db, session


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
    db, session = _mock_db()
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
    db, session = _mock_db()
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
    db, session = _mock_db()
    session.sql.return_value.to_pandas_batches.return_value = iter([pd.DataFrame({"N": [1]})])
    to_json = MagicMock()
    monkeypatch.setattr("mcp_snowflake_server.db_client.to_json", to_json)

    result = await db.execute_bounded_query("SELECT 1")

    assert result.rows == [{"N": 1}]
    assert result.notice is None
    to_json.assert_not_called()


@pytest.mark.parametrize("count", [0, 1, 2])
async def test_execute_bounded_query_exact_row_limit_is_not_truncated(count: int) -> None:
    db, session = _mock_db()
    session.sql.return_value.to_pandas_batches.return_value = iter(
        [pd.DataFrame({"N": list(range(count))})]
    )

    result = await db.execute_bounded_query("SELECT N FROM t", max_rows=2)

    assert result.rows == [{"N": i} for i in range(count)]
    assert result.notice is None


async def test_execute_bounded_query_exact_byte_budget_and_next_row() -> None:
    db, session = _mock_db()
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
    db, session = _mock_db()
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


@pytest.mark.parametrize("closed,expired", [(True, False), (False, True)])
async def test_dead_session_is_closed_and_replaced(closed: bool, expired: bool) -> None:
    db, old = _mock_db()
    old.connection.is_closed.return_value = closed
    old.connection.expired = expired
    _, new = _mock_db()
    new.sql.return_value.to_pandas.return_value = pd.DataFrame({"N": [42]})

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        session_cls.builder.configs.return_value.create.return_value = new
        rows, _ = await db.execute_query("SELECT 42")

    old.close.assert_called_once()
    assert db.session is new
    assert rows == [{"N": 42}]


async def test_live_session_is_reused() -> None:
    db, session = _mock_db()
    session.sql.return_value.to_pandas.return_value = pd.DataFrame({"N": [1]})

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        await db.execute_query("SELECT 1")
        await db.execute_query("SELECT 1")

    session_cls.builder.configs.assert_not_called()
    session.close.assert_not_called()
    assert db.session is session


async def test_expired_during_query_retries_once_on_new_session() -> None:
    db, old = _mock_db()

    def expire(_q: str) -> None:
        old.connection.expired = True
        raise RuntimeError("Authentication token has expired")

    old.sql.side_effect = expire
    _, new = _mock_db()
    new.sql.return_value.to_pandas_batches.return_value = [pd.DataFrame({"N": [7]})]

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        session_cls.builder.configs.return_value.create.return_value = new
        result = await db.execute_bounded_query("SELECT 7")

    assert result.rows == [{"N": 7}]
    old.close.assert_called_once()
    new.sql.assert_called_once_with("SELECT 7")


@pytest.mark.parametrize("retry", [True, False])
@pytest.mark.parametrize("code", [390110, 390111, 390112, 390113, 390114, 390115])
@pytest.mark.parametrize("connector_error", [True, False])
async def test_failed_token_renewal_marks_session_expired(
    retry: bool, code: int, connector_error: bool
) -> None:
    db, old = _mock_db()
    error = (
        OperationalError("Session lost", errno=code)
        if connector_error
        else SnowparkSQLException("Session lost", sql_error_code=code)
    )
    old.sql.side_effect = error
    _, new = _mock_db()
    new.sql.return_value.to_pandas_batches.return_value = [pd.DataFrame({"N": [7]})]
    new.sql.return_value.to_pandas.return_value = pd.DataFrame({"N": [7]})

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        session_cls.builder.configs.return_value.create.return_value = new
        if retry:
            assert (await db.execute_bounded_query("SELECT 7")).rows == [{"N": 7}]
        else:
            with pytest.raises(type(error)) as exc_info:
                await db.execute_query("INSERT INTO t VALUES (7)")
            assert exc_info.value is error
            old.sql.assert_called_once_with("INSERT INTO t VALUES (7)")
            session_cls.builder.configs.assert_not_called()
            rows, _ = await db.execute_query("SELECT 7")
            assert rows == [{"N": 7}]

    old.close.assert_called_once()
    assert db.session is new


async def test_session_lost_during_retry_is_replaced_before_next_query() -> None:
    db, old = _mock_db()
    old.sql.side_effect = SnowparkSQLException("Session lost", sql_error_code=390114)
    _, failed_retry = _mock_db()
    error = SnowparkSQLException("Session lost again", sql_error_code=390113)
    failed_retry.sql.side_effect = error
    _, new = _mock_db()
    new.sql.return_value.to_pandas_batches.return_value = [pd.DataFrame({"N": [7]})]

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        create = session_cls.builder.configs.return_value.create
        create.side_effect = [failed_retry, new]
        with pytest.raises(SnowparkSQLException) as exc_info:
            await db.execute_bounded_query("SELECT 7")
        assert exc_info.value is error
        create.assert_called_once()
        assert failed_retry.connection.expired is True
        failed_retry.sql.assert_called_once_with("SELECT 7")

        assert (await db.execute_bounded_query("SELECT 7")).rows == [{"N": 7}]

    old.close.assert_called_once()
    failed_retry.sql.assert_called_once_with("SELECT 7")
    failed_retry.close.assert_called_once()
    assert db.session is new


async def test_concurrent_expired_reads_reconnect_once_and_both_retry() -> None:
    db, old = _mock_db()
    both_running = threading.Barrier(2, timeout=5)

    def expire(_q: str) -> None:
        both_running.wait()
        old.connection.expired = True
        raise RuntimeError("Authentication token has expired")

    old.sql.side_effect = expire
    _, new = _mock_db()
    new.sql.return_value.to_pandas_batches.return_value = [pd.DataFrame({"N": [7]})]

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        session_cls.builder.configs.return_value.create.return_value = new
        results = await asyncio.gather(
            db.execute_bounded_query("SELECT 7"), db.execute_bounded_query("SELECT 7")
        )

    assert [r.rows for r in results] == [[{"N": 7}], [{"N": 7}]]
    session_cls.builder.configs.return_value.create.assert_called_once()
    old.close.assert_called_once()
    new.close.assert_not_called()


@pytest.mark.parametrize("failure_at", ["reconnect", "retry"])
async def test_expired_retry_failure_logs_and_reraises(
    failure_at: str, caplog: pytest.LogCaptureFixture
) -> None:
    db, old = _mock_db()

    def expire(_q: str) -> None:
        old.connection.expired = True
        raise RuntimeError("Authentication token has expired")

    old.sql.side_effect = expire
    _, new = _mock_db()
    error = RuntimeError("retry failed")

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        create = session_cls.builder.configs.return_value.create
        if failure_at == "reconnect":
            create.side_effect = error
        else:
            create.return_value = new
            new.sql.side_effect = error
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
    db, old = _mock_db()
    error = RuntimeError("Authentication token has expired")

    def expire(_q: str) -> None:
        old.connection.expired = True
        raise error

    old.sql.side_effect = expire

    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        with pytest.raises(RuntimeError) as exc_info:
            await db.execute_query("INSERT INTO t VALUES (1)")

    assert exc_info.value is error
    session_cls.builder.configs.assert_not_called()
    old.sql.assert_called_once()


def test_close_swallows_errors_and_clears_session() -> None:
    db, session = _mock_db()
    session.close.side_effect = RuntimeError("boom")
    db.close()
    assert db.session is None
    db.close()  # no-op when already closed


# ── _init_database ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("config", [{"warehouse": "MY_WH"}, {}])
async def test_init_database_sets_session(config: dict[str, str]) -> None:
    db = SnowflakeDB(config)
    mock_builder = MagicMock()
    mock_builder.configs.return_value = mock_builder
    mock_session = mock_builder.create.return_value

    with patch("mcp_snowflake_server.db_client.Session") as mock_session_cls:
        mock_session_cls.builder = mock_builder
        await db._init_database()

    mock_builder.configs.assert_called_once_with({"client_session_keep_alive": True, **config})
    mock_session.sql.assert_not_called()
    assert db.session is mock_session


async def test_init_database_failure_keeps_old_session() -> None:
    db, old = _mock_db()
    with patch("mcp_snowflake_server.db_client.Session") as mock_session_cls:
        mock_session_cls.builder.configs.return_value.create.side_effect = RuntimeError("no")
        with pytest.raises(ValueError, match="Failed to connect"):
            await db._init_database()
    old.close.assert_not_called()
    assert db.session is old


async def test_init_database_closes_old_session_off_event_loop() -> None:
    db, old = _mock_db()
    new = MagicMock()
    loop = asyncio.get_running_loop()
    started = asyncio.Event()
    release = threading.Event()
    close_thread: list[int] = []

    def close() -> None:
        close_thread.append(threading.get_ident())
        loop.call_soon_threadsafe(started.set)
        release.wait(timeout=2)

    old.close.side_effect = close
    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        session_cls.builder.configs.return_value.create.return_value = new
        task = asyncio.create_task(db._init_database())
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
            assert close_thread[0] != threading.get_ident()
            assert db.session is new
            assert not task.done()
        finally:
            release.set()
            await task

    old.close.assert_called_once()


async def test_init_database_keeps_new_session_when_old_close_fails(
    caplog: pytest.LogCaptureFixture,
) -> None:
    db, old = _mock_db()
    old.close.side_effect = RuntimeError("close failed")
    new = MagicMock()
    with patch("mcp_snowflake_server.db_client.Session") as session_cls:
        session_cls.builder.configs.return_value.create.return_value = new
        await db._init_database()

    assert db.session is new
    assert "Failed to close Snowflake session: close failed" in caplog.text


async def test_stalled_old_session_close_does_not_block_reconnect(
    caplog: pytest.LogCaptureFixture,
) -> None:
    db, old = _mock_db()
    old.connection.is_closed.return_value = True
    release = threading.Event()
    old.close.side_effect = lambda: release.wait(timeout=5)
    new = MagicMock()
    try:
        with (
            patch("mcp_snowflake_server.db_client.Session") as session_cls,
            patch("mcp_snowflake_server.db_client._CLOSE_TIMEOUT_S", 0.05),
        ):
            session_cls.builder.configs.return_value.create.return_value = new
            await asyncio.wait_for(db._ensure_session(), timeout=2)

        assert db.session is new
        assert not db._connect_lock.locked()
        assert "Timed out closing old Snowflake session" in caplog.text
    finally:
        release.set()


@pytest.mark.parametrize("outcome", ["success", "connect_error", "close_error"])
@pytest.mark.parametrize("reconnect", [False, True])
async def test_cancelled_connection_cleans_up_late_result(
    outcome: str, reconnect: bool, caplog: pytest.LogCaptureFixture
) -> None:
    db, old = _mock_db()
    old.connection.expired = True
    new = MagicMock()
    if outcome == "close_error":
        new.close.side_effect = RuntimeError("close failed")
    loop = asyncio.get_running_loop()
    started = asyncio.Event()
    finished = asyncio.Event()
    release = threading.Event()
    to_thread = asyncio.to_thread

    def create() -> MagicMock:
        loop.call_soon_threadsafe(started.set)
        assert release.wait(timeout=5)
        if outcome == "connect_error":
            raise RuntimeError("login failed")
        return new

    async def tracked_to_thread(func: Callable[[], object]) -> object:
        def run() -> object:
            try:
                return func()
            finally:
                loop.call_soon_threadsafe(finished.set)

        return await to_thread(run)

    with (
        patch("mcp_snowflake_server.db_client.Session") as session_cls,
        patch("mcp_snowflake_server.db_client.asyncio.to_thread", tracked_to_thread),
    ):
        session_cls.builder.configs.return_value.create.side_effect = create
        task = (
            asyncio.create_task(db.execute_query("SELECT 1"))
            if reconnect
            else db.start_init_connection()
        )
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(task, timeout=5)
            assert db.session is old
            old.close.assert_not_called()
            db.close()
        finally:
            release.set()
            await asyncio.wait_for(finished.wait(), timeout=5)

    assert db.session is None
    if outcome == "connect_error":
        new.close.assert_not_called()
        assert "login failed" in caplog.text
    else:
        new.close.assert_called_once()
        if outcome == "close_error":
            assert "close failed" in caplog.text


def test_cancelled_connection_is_closed_during_loop_shutdown() -> None:
    db = SnowflakeDB({})
    new = MagicMock()
    release = threading.Event()

    async def main() -> None:
        loop = asyncio.get_running_loop()
        started = asyncio.Event()

        def create() -> MagicMock:
            loop.call_soon_threadsafe(started.set)
            assert release.wait(timeout=5)
            return new

        with patch("mcp_snowflake_server.db_client.Session") as session_cls:
            session_cls.builder.configs.return_value.create.side_effect = create
            task = db.start_init_connection()
            task.add_done_callback(lambda _: release.set())
            await asyncio.wait_for(started.wait(), timeout=5)

    asyncio.run(main())

    new.close.assert_called_once()
    assert db.session is None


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


async def test_cancelling_query_does_not_cancel_shared_initialization() -> None:
    db, session = _mock_db()
    session.sql.return_value.to_pandas.return_value = pd.DataFrame({"N": [1]})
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
    db, _ = _mock_db()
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
