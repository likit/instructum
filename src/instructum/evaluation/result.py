"""Immutable, serializable outcome of one expectation evaluation."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Mapping
from uuid import uuid4

from instructum.evaluation.status import EvaluationStatus


@dataclass(frozen=True, repr=False)
class EvaluationResult:
    evaluation_id: str
    execution_id: str
    expectation_id: str | None
    expectation_description: str
    required: bool
    evaluator: str | None
    evaluator_version: str | None
    status: EvaluationStatus
    reason: str
    expected: Any
    actual: Any
    evaluated_at: datetime
    duration_ms: float
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.status, EvaluationStatus):
            object.__setattr__(self, "status", EvaluationStatus(self.status))
        if not isinstance(self.evaluated_at, datetime) or self.evaluated_at.tzinfo is None:
            raise ValueError("evaluated_at must be a timezone-aware datetime")
        if self.duration_ms < 0:
            raise ValueError("duration_ms must be non-negative")
        object.__setattr__(self, "expected", deepcopy(self.expected))
        object.__setattr__(self, "actual", deepcopy(self.actual))
        object.__setattr__(self, "metadata", MappingProxyType(deepcopy(dict(self.metadata))))

    @property
    def passed(self) -> bool:
        return self.status is EvaluationStatus.PASS

    @property
    def failed(self) -> bool:
        return self.status is EvaluationStatus.FAIL

    @property
    def errored(self) -> bool:
        return self.status is EvaluationStatus.ERROR

    @property
    def skipped(self) -> bool:
        return self.status is EvaluationStatus.SKIPPED

    def __repr__(self) -> str:
        return (
            "EvaluationResult("
            f"evaluation_id={self.evaluation_id!r}, execution_id={self.execution_id!r}, "
            f"expectation_id={self.expectation_id!r}, evaluator={self.evaluator!r}, "
            f"status={self.status.value!r}, reason={self.reason!r}, "
            "expected=<redacted>, actual=<redacted>, metadata=<redacted>)"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "execution_id": self.execution_id,
            "expectation_id": self.expectation_id,
            "expectation_description": self.expectation_description,
            "required": self.required,
            "evaluator": self.evaluator,
            "evaluator_version": self.evaluator_version,
            "status": self.status.value,
            "reason": self.reason,
            "expected": deepcopy(self.expected),
            "actual": deepcopy(self.actual),
            "evaluated_at": self.evaluated_at.isoformat(),
            "duration_ms": self.duration_ms,
            "metadata": deepcopy(dict(self.metadata)),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvaluationResult":
        allowed = {
            "evaluation_id", "execution_id", "expectation_id", "expectation_description",
            "required", "evaluator", "evaluator_version", "status", "reason", "expected",
            "actual", "evaluated_at", "duration_ms", "metadata",
        }
        if not isinstance(data, dict):
            raise TypeError("evaluation result data must be a dictionary")
        unknown = set(data) - allowed
        if unknown:
            raise ValueError(f"Unknown evaluation result field(s): {', '.join(sorted(unknown))}")
        values = dict(data)
        values["status"] = EvaluationStatus(values["status"])
        values["evaluated_at"] = datetime.fromisoformat(values["evaluated_at"])
        return cls(**values)

    @classmethod
    def from_json(cls, value: str) -> "EvaluationResult":
        try:
            return cls.from_dict(json.loads(value))
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid evaluation result JSON: {exc}") from exc


def create_evaluation_result(
    expectation: Any,
    execution_result: Any,
    *,
    evaluator: str | None,
    evaluator_version: str | None,
    status: EvaluationStatus,
    reason: str,
    expected: Any = None,
    actual: Any = None,
    started_clock: float,
    evaluated_at: datetime,
    metadata: Mapping[str, Any] | None = None,
    evaluation_id: str | None = None,
) -> EvaluationResult:
    """Shared result construction for built-in and custom evaluators."""
    from time import perf_counter

    duration_ms = max(0.0, (perf_counter() - started_clock) * 1000)
    return EvaluationResult(
        evaluation_id=evaluation_id or str(uuid4()),
        execution_id=execution_result.execution_id,
        expectation_id=expectation.id,
        expectation_description=expectation.description,
        required=expectation.required,
        evaluator=evaluator,
        evaluator_version=evaluator_version,
        status=status,
        reason=reason,
        expected=expected,
        actual=actual,
        evaluated_at=evaluated_at,
        duration_ms=duration_ms,
        metadata=metadata or {},
    )
