"""Expected observable behavior for a scenario."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from instructum.exceptions import ExpectationError
from instructum.testing._serialization import from_json, reject_unknown, to_json


@dataclass
class Expectation:
    description: str
    id: str | None = None
    evaluator: str | None = None
    parameters: dict[str, Any] = field(default_factory=dict)
    required: bool = True
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.description, str) or not self.description.strip():
            raise ExpectationError("expectation description must be a non-empty string")
        if self.id is not None and (not isinstance(self.id, str) or not self.id.strip()):
            raise ExpectationError("expectation id must be a non-empty string when provided")
        if self.evaluator is not None and not isinstance(self.evaluator, str):
            raise ExpectationError("evaluator must be a string or None")
        if not isinstance(self.parameters, dict) or not isinstance(self.metadata, dict):
            raise ExpectationError("expectation parameters and metadata must be dictionaries")
        if not isinstance(self.required, bool):
            raise ExpectationError("required must be a boolean")
        if not isinstance(self.tags, list) or any(not isinstance(tag, str) for tag in self.tags):
            raise ExpectationError("expectation tags must be a list of strings")

    def to_dict(self) -> dict[str, Any]:
        return {
            "description": self.description,
            "id": self.id,
            "evaluator": self.evaluator,
            "parameters": self.parameters,
            "required": self.required,
            "tags": self.tags,
            "metadata": self.metadata,
        }

    def to_json(self) -> str:
        return to_json(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Expectation":
        reject_unknown(data, {"description", "id", "evaluator", "parameters", "required", "tags", "metadata"}, "expectation")
        return cls(**data)

    @classmethod
    def from_json(cls, value: str) -> "Expectation":
        return from_json(value, cls.from_dict)
