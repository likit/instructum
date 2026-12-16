"""Immutable structured results from successful instruction executions."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4


@dataclass(frozen=True, repr=False)
class ExecutionResult:
    execution_id: str
    instruction_id: str | None
    instruction_version: str | None
    instruction_hash: str
    model: str
    adapter: str
    input: str = field(repr=False)
    output: str = field(repr=False)
    started_at: datetime
    completed_at: datetime
    duration_ms: float

    def __repr__(self) -> str:
        return (
            "ExecutionResult("
            f"execution_id={self.execution_id!r}, instruction_id={self.instruction_id!r}, "
            f"instruction_version={self.instruction_version!r}, instruction_hash={self.instruction_hash!r}, "
            f"model={self.model!r}, adapter={self.adapter!r}, input=<redacted>, output=<redacted>, "
            f"started_at={self.started_at!r}, completed_at={self.completed_at!r}, "
            f"duration_ms={self.duration_ms!r})"
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible copy of the result fields."""
        return {
            "execution_id": self.execution_id,
            "instruction_id": self.instruction_id,
            "instruction_version": self.instruction_version,
            "instruction_hash": self.instruction_hash,
            "model": self.model,
            "adapter": self.adapter,
            "input": self.input,
            "output": self.output,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat(),
            "duration_ms": self.duration_ms,
        }

    def to_json(self) -> str:
        """Serialize the result as Unicode-preserving JSON."""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExecutionResult":
        """Reconstruct a result from :meth:`to_dict` output."""
        values = dict(data)
        values["started_at"] = datetime.fromisoformat(values["started_at"])
        values["completed_at"] = datetime.fromisoformat(values["completed_at"])
        return cls(**values)

    @classmethod
    def from_json(cls, value: str) -> "ExecutionResult":
        """Reconstruct a result from :meth:`to_json` output."""
        return cls.from_dict(json.loads(value))
