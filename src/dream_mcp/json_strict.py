"""Strict JSON serialization and parsing utilities enforcing allow_nan=False."""

from __future__ import annotations

import json
import math
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fastapi.responses import Response


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant ({token}) is prohibited")


def _is_finite_json(value: Any) -> bool:
    """Fast-path check with zero path f-string formatting."""
    tv = type(value)
    if tv is int or tv is str or tv is bool or value is None:
        return True
    if tv is float:
        return math.isfinite(value)
    if tv is dict or isinstance(value, dict):
        isfinite = math.isfinite
        for key, item in value.items():
            if type(key) is not str and not isinstance(key, str):
                return False
            ti = type(item)
            if ti is int or ti is str or ti is bool or item is None:
                continue
            if ti is float:
                if not isfinite(item):
                    return False
                continue
            if not _is_finite_json(item):
                return False
        return True
    if tv is list or tv is tuple or isinstance(value, (list, tuple)):
        isfinite = math.isfinite
        for item in value:
            ti = type(item)
            if ti is int or ti is str or ti is bool or item is None:
                continue
            if ti is float:
                if not isfinite(item):
                    return False
                continue
            if not _is_finite_json(item):
                return False
        return True
    if isinstance(value, bool) or isinstance(value, (str, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    return False


def assert_no_nan_or_inf(value: Any, path: str = "$") -> None:
    """Recursively verify that a JSON-compatible object contains no NaN/Inf floats."""
    if _is_finite_json(value):
        return
    tv = type(value)
    if tv is int or tv is str or tv is bool or value is None:
        return
    if tv is float:
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float disallowed at {path}")
        return
    if tv is dict or isinstance(value, dict):
        isfinite = math.isfinite
        for key, item in value.items():
            if type(key) is not str and not isinstance(key, str):
                raise ValueError(f"JSON object key must be str at {path}: got {type(key).__name__}")
            ti = type(item)
            if ti is int or ti is str or ti is bool or item is None:
                continue
            if ti is float:
                if not isfinite(item):
                    raise ValueError(f"Non-finite float disallowed at {path}.{key}")
                continue
            assert_no_nan_or_inf(item, f"{path}.{key}")
        return
    if tv is list or tv is tuple or isinstance(value, (list, tuple)):
        isfinite = math.isfinite
        for idx, item in enumerate(value):
            ti = type(item)
            if ti is int or ti is str or ti is bool or item is None:
                continue
            if ti is float:
                if not isfinite(item):
                    raise ValueError(f"Non-finite float disallowed at {path}[{idx}]")
                continue
            assert_no_nan_or_inf(item, f"{path}[{idx}]")
        return
    if isinstance(value, bool) or isinstance(value, (str, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float disallowed at {path}")
        return
    raise TypeError(f"Unsupported non-JSON value type at {path}: {type(value).__name__}")


def strict_json_dumps(payload: Any, *, sort_keys: bool = True) -> str:
    """Serialize payload to compact UTF-8 JSON with allow_nan=False."""
    try:
        return json.dumps(
            payload,
            allow_nan=False,
            sort_keys=sort_keys,
            separators=(",", ":"),
            ensure_ascii=False,
        )
    except (ValueError, TypeError):
        assert_no_nan_or_inf(payload)
        raise


def strict_json_loads(raw: str | bytes) -> Any:
    """Parse JSON rejecting NaN, Infinity, and -Infinity constants."""
    text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else raw
    return json.loads(text, parse_constant=_reject_non_finite_constant)


def __getattr__(name: str) -> Any:
    """Lazily bind StrictJSONResponse so CLI imports never pay FastAPI startup cost."""
    if name == "StrictJSONResponse":
        from fastapi.responses import Response as _Response

        class StrictJSONResponse(_Response):
            """FastAPI Response enforcing UTF-8 strict JSON with allow_nan=False."""

            media_type = "application/json"

            def render(self, content: Any) -> bytes:
                return strict_json_dumps(content).encode("utf-8")

        globals()["StrictJSONResponse"] = StrictJSONResponse
        return StrictJSONResponse
    raise AttributeError(f"module 'dream_mcp.json_strict' has no attribute {name!r}")
