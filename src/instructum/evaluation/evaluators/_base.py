"""Common deterministic evaluator mechanics."""

from time import perf_counter

from instructum.evaluation.base import result_for
from instructum.evaluation.status import EvaluationStatus


class DeterministicEvaluator:
    name = ""
    version = "1.0.0"

    def _result(self, expectation, execution_result, *, passed, reason, expected, actual, started, metadata=None):
        return result_for(
            expectation,
            execution_result,
            status=EvaluationStatus.PASS if passed else EvaluationStatus.FAIL,
            reason=reason,
            expected=expected,
            actual=actual,
            evaluator=self.name,
            evaluator_version=self.version,
            metadata={"parameters": expectation.parameters, **(metadata or {})},
            started_clock=started,
        )

    @staticmethod
    def _start():
        return perf_counter()


def require_parameters(expectation, required, allowed=None):
    params = expectation.parameters
    missing = set(required) - set(params)
    if missing:
        from instructum.exceptions import EvaluatorConfigurationError

        raise EvaluatorConfigurationError(f"Missing required evaluator parameter(s): {', '.join(sorted(missing))}")
    unexpected = set(params) - (set(allowed) if allowed is not None else set(required))
    if unexpected:
        from instructum.exceptions import EvaluatorConfigurationError

        raise EvaluatorConfigurationError(f"Unexpected evaluator parameter(s): {', '.join(sorted(unexpected))}")
    return params


def require_bool(params, key, default):
    value = params.get(key, default)
    if not isinstance(value, bool):
        from instructum.exceptions import EvaluatorConfigurationError

        raise EvaluatorConfigurationError(f"Evaluator parameter {key!r} must be a boolean")
    return value
