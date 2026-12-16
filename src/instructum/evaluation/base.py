"""Evaluator protocol and shared helper for producing evaluation results."""

from __future__ import annotations

from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Protocol, runtime_checkable

from instructum.evaluation.result import EvaluationResult, create_evaluation_result
from instructum.evaluation.status import EvaluationStatus
from instructum.execution.result import ExecutionResult
from instructum.testing.expectation import Expectation


@runtime_checkable
class Evaluator(Protocol):
    name: str
    version: str

    def evaluate(self, expectation: Expectation, execution_result: ExecutionResult) -> EvaluationResult:
        ...


def result_for(
    expectation: Expectation,
    execution_result: ExecutionResult,
    *,
    status: EvaluationStatus,
    reason: str,
    expected: Any = None,
    actual: Any = None,
    evaluator: str | None = None,
    evaluator_version: str | None = None,
    metadata: dict[str, Any] | None = None,
    started_clock: float | None = None,
) -> EvaluationResult:
    """Build results consistently, including IDs, UTC timestamps and timing."""
    return create_evaluation_result(
        expectation,
        execution_result,
        evaluator=evaluator if evaluator is not None else expectation.evaluator,
        evaluator_version=evaluator_version,
        status=status,
        reason=reason,
        expected=expected,
        actual=actual,
        started_clock=perf_counter() if started_clock is None else started_clock,
        evaluated_at=datetime.now(timezone.utc),
        metadata=metadata,
    )
