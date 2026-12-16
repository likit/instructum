"""Strict JSON object field equality evaluator."""

import json

from instructum.exceptions import EvaluatorConfigurationError
from instructum.evaluation.evaluators._base import DeterministicEvaluator, require_parameters

_MISSING = object()


class JsonFieldEqualsEvaluator(DeterministicEvaluator):
    name = "json_field_equals"

    def evaluate(self, expectation, execution_result):
        started = self._start()
        params = require_parameters(expectation, {"field", "value"}, {"field", "value"})
        field = params["field"]
        if not isinstance(field, str) or not field or any(not part for part in field.split(".")):
            raise EvaluatorConfigurationError("Evaluator parameter 'field' must be a non-empty dot-separated string")
        expected = params["value"]
        try:
            document = json.loads(
                execution_result.output,
                parse_constant=self._reject_constant,
                object_pairs_hook=self._reject_duplicate_keys,
            )
        except (json.JSONDecodeError, ValueError) as exc:
            return self._result(expectation, execution_result, passed=False, reason="Model output is not valid strict JSON", expected=expected, actual="<invalid JSON>", started=started)
        actual = document
        for key in field.split("."):
            if not isinstance(actual, dict) or key not in actual:
                actual = _MISSING
                break
            actual = actual[key]
        if actual is _MISSING:
            return self._result(expectation, execution_result, passed=False, reason=f"JSON field {field!r} is missing", expected=expected, actual="<missing>", started=started)
        passed = type(actual) is type(expected) and actual == expected
        return self._result(expectation, execution_result, passed=passed, reason=f"JSON field {field!r} {'equals' if passed else 'does not equal'} the expected value", expected=expected, actual=actual, started=started)

    @staticmethod
    def _reject_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")

    @staticmethod
    def _reject_duplicate_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON object key")
            result[key] = value
        return result
