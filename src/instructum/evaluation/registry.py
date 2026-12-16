"""Independent registry and dispatch for evaluation strategies."""

from __future__ import annotations

from datetime import datetime, timezone
from copy import deepcopy
from time import perf_counter
from typing import Iterable
from uuid import uuid4

from instructum.evaluation.base import Evaluator
from instructum.evaluation.evaluators import (
    ContainsEvaluator,
    ExactMatchEvaluator,
    JsonFieldEqualsEvaluator,
    MaxWordsEvaluator,
    NotContainsEvaluator,
    RegexEvaluator,
)
from instructum.evaluation.result import EvaluationResult
from instructum.evaluation.status import EvaluationStatus
from instructum.exceptions import EvaluatorConfigurationError
from instructum.execution.result import ExecutionResult
from instructum.testing.expectation import Expectation


class EvaluatorRegistry:
    """Map evaluator names to instances without shared global state."""

    def __init__(self) -> None:
        self._evaluators: dict[str, Evaluator] = {}

    @classmethod
    def default(cls) -> "EvaluatorRegistry":
        registry = cls()
        for evaluator in (
            ExactMatchEvaluator(), ContainsEvaluator(), NotContainsEvaluator(),
            RegexEvaluator(), MaxWordsEvaluator(), JsonFieldEqualsEvaluator(),
        ):
            registry.register(evaluator)
        return registry

    def register(self, evaluator: Evaluator, *, replace: bool = False) -> None:
        name = getattr(evaluator, "name", None)
        version = getattr(evaluator, "version", None)
        if not isinstance(name, str) or not name or name.strip() != name:
            raise ValueError("evaluator name must be a non-empty identifier without surrounding whitespace")
        if not isinstance(version, str) or not version:
            raise ValueError("evaluator version must be a non-empty string")
        if not callable(getattr(evaluator, "evaluate", None)):
            raise TypeError("evaluator must provide a callable evaluate(expectation, execution_result) method")
        if name in self._evaluators and not replace:
            raise ValueError(f"evaluator {name!r} is already registered")
        self._evaluators[name] = evaluator

    def get(self, name: str) -> Evaluator:
        try:
            return self._evaluators[name]
        except KeyError as exc:
            raise KeyError(f"unknown evaluator {name!r}") from exc

    def unregister(self, name: str) -> Evaluator:
        try:
            return self._evaluators.pop(name)
        except KeyError as exc:
            raise KeyError(f"unknown evaluator {name!r}") from exc

    def is_registered(self, name: str) -> bool:
        return name in self._evaluators

    def list_evaluators(self) -> list[str]:
        return list(self._evaluators)

    def evaluate(self, expectation: Expectation, execution_result: ExecutionResult) -> EvaluationResult:
        if not isinstance(expectation, Expectation):
            raise TypeError("expectation must be an Expectation")
        if not isinstance(execution_result, ExecutionResult):
            raise TypeError("execution_result must be an ExecutionResult")
        evaluator_name = expectation.evaluator
        started = perf_counter()
        if evaluator_name is None:
            return self._status_result(expectation, execution_result, EvaluationStatus.SKIPPED, "No evaluator is specified", started_clock=started)
        evaluator = self._evaluators.get(evaluator_name)
        if evaluator is None:
            return self._status_result(
                expectation, execution_result, EvaluationStatus.ERROR,
                f"Unknown evaluator {evaluator_name!r}", evaluator=evaluator_name,
                metadata={"error_type": "UnknownEvaluator"},
                started_clock=started,
            )
        try:
            result = evaluator.evaluate(expectation, execution_result)
            if not isinstance(result, EvaluationResult):
                raise TypeError("evaluator did not return an EvaluationResult")
            if result.execution_id != execution_result.execution_id:
                raise ValueError("evaluator result references a different execution")
            return result
        except Exception as exc:
            # The exception text is intentionally omitted because custom evaluators
            # may accidentally include input/output content in it.
            detail = str(exc) if isinstance(exc, EvaluatorConfigurationError) else type(exc).__name__
            return self._status_result(
                expectation, execution_result, EvaluationStatus.ERROR,
                f"Evaluator {evaluator_name!r} could not complete: {detail}",
                evaluator=evaluator_name,
                evaluator_version=getattr(evaluator, "version", None),
                metadata={"error_type": type(exc).__name__},
                started_clock=started,
            )

    def evaluate_all(
        self,
        expectations: Iterable[Expectation],
        execution_result: ExecutionResult,
    ) -> list[EvaluationResult]:
        return [self.evaluate(expectation, execution_result) for expectation in expectations]

    @staticmethod
    def _status_result(
        expectation,
        execution_result,
        status,
        reason,
        *,
        evaluator=None,
        evaluator_version=None,
        metadata=None,
        started_clock=None,
    ):
        return EvaluationResult(
            evaluation_id=str(uuid4()),
            execution_id=execution_result.execution_id,
            expectation_id=expectation.id,
            expectation_description=expectation.description,
            required=expectation.required,
            evaluator=evaluator,
            evaluator_version=evaluator_version,
            status=status,
            reason=reason,
            expected=expectation.parameters,
            actual=None,
            evaluated_at=datetime.now(timezone.utc),
            duration_ms=max(0.0, (perf_counter() - started_clock) * 1000) if started_clock is not None else 0.0,
            metadata={"parameters": deepcopy(expectation.parameters), **(metadata or {})},
        )
