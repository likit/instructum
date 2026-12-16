"""Literal substring absence evaluator."""

from instructum.exceptions import EvaluatorConfigurationError
from instructum.evaluation.evaluators._base import DeterministicEvaluator, require_bool, require_parameters


class NotContainsEvaluator(DeterministicEvaluator):
    name = "not_contains"

    def evaluate(self, expectation, execution_result):
        started = self._start()
        params = require_parameters(expectation, {"text"}, {"text", "case_sensitive"})
        text = params["text"]
        if not isinstance(text, str) or not text:
            raise EvaluatorConfigurationError("Evaluator parameter 'text' must be a non-empty string")
        case_sensitive = require_bool(params, "case_sensitive", False)
        output = execution_result.output
        haystack, needle = (output, text) if case_sensitive else (output.casefold(), text.casefold())
        passed = needle not in haystack
        return self._result(expectation, execution_result, passed=passed, reason=f"Output {'does not contain' if passed else 'contains'} the forbidden text", expected=text, actual=output, started=started)
