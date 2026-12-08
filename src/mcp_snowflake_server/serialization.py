"""
Simple serialization utilities for Snowflake data types.
Handles both JSON and YAML serialization consistently.
"""

import json
import math
from datetime import date, time
from decimal import Decimal

import pandas as pd
import yaml


def _serialize_value(obj: object) -> object:
    """Convert Snowflake-specific types to serializable values"""
    if obj is pd.NaT:
        return None
    elif isinstance(obj, (pd.Timestamp, date, time)):
        return obj.isoformat()
    elif isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, float) and math.isnan(obj):
        return None
    elif isinstance(obj, (bytes, bytearray)):
        # Snowflake's default BINARY_OUTPUT_FORMAT; round-trips via TO_BINARY(x, 'HEX').
        return obj.hex().upper()
    else:
        return obj


def _clean(obj: object) -> object:
    # json.dumps writes floats itself (NaN -> invalid JSON), so convert leaves before dumping.
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    value = _serialize_value(obj)
    if isinstance(value, float) and math.isinf(value):
        # Snowflake's spelling; 'inf'::FLOAT reads it back. YAML keeps its native !!float.
        return "inf" if value > 0 else "-inf"
    return value


def _yaml_representer(dumper: yaml.Dumper, data: object) -> yaml.Node:
    """YAML representer for Snowflake types"""
    serialized = _serialize_value(data)

    if serialized is None:
        return dumper.represent_scalar("tag:yaml.org,2002:null", "")
    elif isinstance(serialized, bool):
        return dumper.represent_scalar("tag:yaml.org,2002:bool", str(serialized).lower())
    elif isinstance(serialized, int):
        return dumper.represent_scalar("tag:yaml.org,2002:int", str(serialized))
    elif isinstance(serialized, float):
        return dumper.represent_float(serialized)
    else:
        return dumper.represent_scalar("tag:yaml.org,2002:str", str(serialized))


# Custom YAML dumper
class SnowflakeDumper(yaml.SafeDumper):
    pass


# Register all Snowflake types with YAML
SnowflakeDumper.add_representer(date, _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(time, _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(pd.Timestamp, _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(type(pd.NaT), _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(Decimal, _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(float, _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(bytes, _yaml_representer)  # type: ignore[arg-type]
SnowflakeDumper.add_representer(bytearray, _yaml_representer)  # type: ignore[arg-type]


# Public API
def to_yaml(data: object) -> str:
    """Convert data to YAML with Snowflake type handling"""
    result = yaml.dump(data, Dumper=SnowflakeDumper, indent=2, sort_keys=False)
    return result if result is not None else ""


def to_json(data: object) -> str:
    """Convert data to JSON with Snowflake type handling"""
    return json.dumps(_clean(data), indent=2)
