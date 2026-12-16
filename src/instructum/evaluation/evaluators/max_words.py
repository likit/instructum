"""Whitespace-delimited maximum word count evaluator."""

from instructum.exceptions import EvaluatorConfigurationError
from instructum.evaluation.evaluators._base import DeterministicEvaluator, require_parameters


class MaxWordsEvaluator(DeterministicEvaluator):
    name = "max_words"

    def evaluate(self, expectation, execution_result):
        started = self._start()
        params = require_parameters(expectation, {"value"})
        maximum = params["value"]
        if isinstance(maximum, bool) or not isinstance(maximum, int) or maximum < 0:
            raise EvaluatorConfigurationError("Evaluator parameter 'value' must be a non-negative integer")
        count = len(execution_result.output.split())
        passed = count <= maximum
        return self._result(expectation, execution_result, passed=passed, reason=f"Output contains {count} whitespace-separated words; maximum is {maximum}", expected=maximum, actual=count, started=started)
