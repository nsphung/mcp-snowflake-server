from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any, cast

import pytest
from snowflake.connector.aio import SnowflakeConnection

from mcp_snowflake_server.db_client import SnowflakeDB


def _col_name(col: str) -> str:
    return col[1:-1] if col.startswith('"') and col.endswith('"') else col.upper()


class _FakeCursor:
    def __init__(self, conn: _FakeConnection) -> None:
        self._conn = conn
        self._rows: list[dict[str, Any]] = []
        self._pos = 0

    async def __aenter__(self) -> _FakeCursor:
        return self

    async def __aexit__(self, *_: object) -> None:
        pass

    async def execute(self, sql_string: str) -> _FakeCursor:
        self._rows = self._conn._dispatch(sql_string)
        self._pos = 0
        return self

    async def fetchall(self) -> list[dict[str, Any]]:
        rows = self._rows[self._pos :]
        self._pos = len(self._rows)
        return rows

    async def fetchmany(self, size: int = 1) -> list[dict[str, Any]]:
        rows = self._rows[self._pos : self._pos + size]
        self._pos += len(rows)
        return rows


class _FakeConnection:
    def __init__(self) -> None:
        self.expired = False
        self._closed = False
        self._routes: dict[str, Callable[[_FakeConnection], list[dict[str, Any]]]] = {}

    def is_closed(self) -> bool:
        return self._closed

    async def close(self) -> None:
        self._closed = True

    def cursor(self, _cursor_class: object = None) -> _FakeCursor:
        return _FakeCursor(self)

    def create_dataframe(
        self, rows: Sequence[Sequence[Any]], schema: Sequence[str]
    ) -> list[dict[str, Any]]:
        cols = [_col_name(c) for c in schema]
        return [dict(zip(cols, row)) for row in rows]

    def _dispatch(self, sql_string: str) -> list[dict[str, Any]]:
        for needle, factory in self._routes.items():
            if needle.upper() in sql_string.upper():
                return factory(self)
        raise RuntimeError(f"Unexpected SQL in local test: {sql_string!r}")


@pytest.fixture
def fake_connection() -> _FakeConnection:
    return _FakeConnection()


@pytest.fixture
def fake_db(fake_connection: _FakeConnection) -> SnowflakeDB:
    """SnowflakeDB with an in-memory fake connection injected."""
    db = SnowflakeDB({})
    db.connection = cast(SnowflakeConnection, fake_connection)
    return db


@pytest.fixture
def patched_sql(
    fake_connection: _FakeConnection,
) -> dict[str, Callable[[_FakeConnection], list[dict[str, Any]]]]:
    """Route cursor.execute(query) to row lists by keyword matching."""
    return fake_connection._routes


@pytest.fixture
def sample_rows() -> list[dict[str, Any]]:
    return [
        {"NAME": "MYDB", "VALUE": Decimal("3.14"), "TS": datetime(2024, 1, 1)},
        {"NAME": "OTHERDB", "VALUE": Decimal("0"), "TS": None},
    ]
