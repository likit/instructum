"""Inline or external text input for a behavioral scenario."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from instructum.exceptions import FixtureError
from instructum.testing._serialization import from_json, reject_unknown, to_json


@dataclass
class Fixture:
    id: str
    content: str | None = None
    path: str | None = None
    description: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise FixtureError("fixture id must be a non-empty string")
        if (self.content is None) == (self.path is None):
            raise FixtureError("fixture must specify exactly one of content or path")
        if self.content is not None and not isinstance(self.content, str):
            raise FixtureError("fixture content must be a string or None")
        if self.path is not None and (not isinstance(self.path, str) or not self.path.strip()):
            raise FixtureError("fixture path must be a non-empty string")
        if not isinstance(self.description, str):
            raise FixtureError("fixture description must be a string")
        if not isinstance(self.metadata, dict):
            raise FixtureError("fixture metadata must be a dictionary")

    def resolve_content(self, base_dir: str | Path | None = None) -> str:
        """Return inline content or lazily read a UTF-8 file reference."""
        if self.content is not None:
            return self.content
        path = Path(self.path)  # type: ignore[arg-type]
        if not path.is_absolute() and base_dir is not None:
            path = Path(base_dir) / path
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise FixtureError(f"Fixture {self.id!r} file does not exist: {path}") from exc
        except (OSError, UnicodeError) as exc:
            raise FixtureError(f"Could not read fixture {self.id!r} from {path}: {exc}") from exc

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "content": self.content, "path": self.path, "description": self.description, "metadata": self.metadata}

    def to_json(self) -> str:
        return to_json(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Fixture":
        reject_unknown(data, {"id", "content", "path", "description", "metadata"}, "fixture")
        return cls(**data)

    @classmethod
    def from_json(cls, value: str) -> "Fixture":
        return from_json(value, cls.from_dict)
