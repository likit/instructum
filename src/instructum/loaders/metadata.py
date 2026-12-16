"""Shared TOML and metadata helpers for document loaders."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from instructum.exceptions import InvalidMetadataError

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - exercised on Python 3.10
    try:
        import tomli as tomllib
    except ImportError:  # type: ignore[no-redef]
        tomllib = None  # type: ignore[assignment,misc]

RECOGNIZED_FIELDS = {"id", "title", "version"}
PROTECTED_METADATA = {"content", "source", "format", "page_count", "pages_without_text"}


def parse_toml(text: str, source: Path) -> dict[str, Any]:
    if tomllib is None:
        raise InvalidMetadataError(
            f"Cannot parse TOML metadata in {source}: Python 3.10 requires the 'tomli' package"
        )
    try:
        value = tomllib.loads(text)
    except Exception as exc:
        raise InvalidMetadataError(f"Invalid TOML metadata in {source}: {exc}") from exc
    if not isinstance(value, dict):
        raise InvalidMetadataError(f"TOML metadata in {source} must be a table")
    return value


def read_sidecar(path: Path) -> dict[str, Any]:
    sidecar = path.with_suffix(".toml")
    if not sidecar.is_file():
        return {}
    try:
        return parse_toml(sidecar.read_text(encoding="utf-8"), sidecar)
    except OSError as exc:
        raise InvalidMetadataError(f"Could not read metadata file {sidecar}: {exc}") from exc


def split_metadata(values: dict[str, Any], source: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    fields: dict[str, Any] = {}
    extras: dict[str, Any] = {}
    for key, value in values.items():
        if not isinstance(key, str):
            raise InvalidMetadataError(f"Metadata keys in {source} must be strings")
        if key in PROTECTED_METADATA:
            raise InvalidMetadataError(f"Metadata key {key!r} in {source} is reserved")
        if key in RECOGNIZED_FIELDS:
            if value is not None and not isinstance(value, str):
                raise InvalidMetadataError(f"Metadata field {key!r} in {source} must be a string")
            fields[key] = value
        else:
            extras[key] = value
    return fields, extras
