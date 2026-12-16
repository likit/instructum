"""Complete string comparison evaluator."""

from instructum.exceptions import EvaluatorConfigurationError
from instructum.evaluation.evaluators._base import DeterministicEvaluator, require_bool, require_parameters


class ExactMatchEvaluator(DeterministicEvaluator):
    name = "exact_match"

    def evaluate(self, expectation, execution_result):
        started = self._start()
        params = require_parameters(expectation, {"value"}, {"value", "case_sensitive", "strip"})
        expected = params["value"]
        if not isinstance(expected, str):
            raise EvaluatorConfigurationError("Evaluator parameter 'value' must be a string")
        case_sensitive = require_bool(params, "case_sensitive", True)
        strip = require_bool(params, "strip", False)
        actual = execution_result.output
        left, right = (actual.strip(), expected.strip()) if strip else (actual, expected)
        if not case_sensitive:
            left, right = left.casefold(), right.casefold()
        passed = left == right
        return self._result(expectation, execution_result, passed=passed, reason="Output exactly matches the expected value" if passed else "Output does not exactly match the expected value", expected=expected, actual=actual, started=started)
