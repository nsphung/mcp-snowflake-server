import json
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pandas as pd
import pytest
import yaml

from mcp_snowflake_server.serialization import (
    _serialize_value,
    to_json,
    to_yaml,
)


@pytest.mark.parametrize(
    "value,expected",
    [
        (pd.NaT, None),
        (pd.Timestamp("2024-03-15 10:00:00"), "2024-03-15T10:00:00"),
        (date(2024, 3, 15), "2024-03-15"),
        (time(13, 30, 0, 123000), "13:30:00.123000"),
        (Decimal("3.14"), 3.14),
        (float("nan"), None),
        ("hello", "hello"),
        (42, 42),
        (True, True),
        (None, None),
    ],
)
def test_serialize_value(value: object, expected: object) -> None:
    result = _serialize_value(value)
    if expected is None:
        assert result is None
    elif isinstance(expected, float):
        assert isinstance(result, (int, float))
        assert abs(float(result) - expected) < 1e-9  # noqa: PLR2004
    else:
        assert result == expected


def test_to_json_roundtrip() -> None:
    data = {
        "name": "test",
        "value": Decimal("1.23"),
        "ts": pd.Timestamp("2024-01-01"),
        "dt": date(2024, 1, 1),
        "nat": pd.NaT,
        "nan_val": float("nan"),
        "t": time(13, 30),
        "rows": [{"k": float("nan")}],
    }
    result = to_json(data)
    assert "NaN" not in result
    parsed = json.loads(result)
    assert parsed["name"] == "test"
    assert abs(parsed["value"] - 1.23) < 1e-9  # noqa: PLR2004
    assert parsed["ts"] == "2024-01-01T00:00:00"
    assert parsed["dt"] == "2024-01-01"
    assert parsed["nat"] is None
    assert parsed["nan_val"] is None
    assert parsed["t"] == "13:30:00"
    assert parsed["rows"] == [{"k": None}]


def test_to_yaml_time_is_string() -> None:
    assert yaml.safe_load(to_yaml({"t": time(13, 30)})) == {"t": "13:30:00"}


def test_to_yaml_returns_str() -> None:
    result = to_yaml({"key": "value"})
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.parametrize(
    "value,expected",
    [
        (date(2024, 2, 29), "2024-02-29"),
        (pd.Timestamp("2024-03-15 10:11:12"), "2024-03-15T10:11:12"),
        (
            pd.Timestamp("2024-03-15T10:11:12.123456789+05:30"),
            "2024-03-15T10:11:12.123456789+05:30",
        ),
    ],
)
def test_to_yaml_date_and_pandas_timestamp_are_strings(value: object, expected: str) -> None:
    parsed = yaml.safe_load(to_yaml({"value": value}))
    assert type(parsed["value"]) is str
    assert parsed["value"] == expected


@pytest.mark.parametrize(
    "value",
    [
        datetime(2024, 3, 15, 10, 11, 12, 123456),
        datetime(2024, 3, 15, 10, 11, 12, tzinfo=timezone(timedelta(hours=5, minutes=30))),
    ],
)
def test_to_yaml_datetime_roundtrip(value: datetime) -> None:
    parsed = yaml.safe_load(to_yaml({"value": value}))
    assert type(parsed["value"]) is datetime
    assert parsed["value"] == value


def test_to_yaml_nat_is_null() -> None:
    result = to_yaml({"ts": pd.NaT})
    assert "null" in result or result.strip().endswith(":")


def test_to_yaml_decimal_as_float() -> None:
    result = to_yaml({"v": Decimal("2.5")})
    assert "2.5" in result


def test_to_yaml_empty_dict() -> None:
    result = to_yaml({})
    assert isinstance(result, str)


@pytest.mark.parametrize("value", [b"\x00\xffab", bytearray(b"\x00\xffab")])
def test_binary_is_upper_hex(value: bytes) -> None:
    assert _serialize_value(value) == "00FF6162"
    assert yaml.safe_load(to_yaml({"b": value})) == {"b": "00FF6162"}
    assert json.loads(to_json({"b": value})) == {"b": "00FF6162"}


def test_to_json_infinity_is_snowflake_string() -> None:
    data = {"rows": [{"i": float("inf"), "n": float("-inf"), "d": Decimal("Infinity")}]}
    result = to_json(data)
    assert "Infinity" not in result
    assert json.loads(result) == {"rows": [{"i": "inf", "n": "-inf", "d": "inf"}]}
    assert yaml.safe_load(to_yaml({"i": float("inf")})) == {"i": float("inf")}
