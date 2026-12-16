"""Shared strict serialization helpers for behavioral specifications."""

from __future__ import annotations

import json
from typing import Any


def reject_unknown(data: dict[str, Any], allowed: set[str], kind: str) -> None:
    if not isinstance(data, dict):
        raise TypeError(f"{kind} data must be a dictionary")
    unknown = set(data) - allowed
    if unknown:
        names = ", ".join(sorted(str(name) for name in unknown))
        raise ValueError(f"Unknown {kind} field(s): {names}")


def to_json(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False)


def from_json(value: str, factory: Any) -> Any:
    try:
        data = json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    return factory(data)
