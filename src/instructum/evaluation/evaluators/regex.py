"""Regular expression evaluator; patterns should come from trusted specifications."""

import re

from instructum.exceptions import EvaluatorConfigurationError
from instructum.evaluation.evaluators._base import DeterministicEvaluator, require_bool, require_parameters


class RegexEvaluator(DeterministicEvaluator):
    name = "regex"

    def evaluate(self, expectation, execution_result):
        started = self._start()
        params = require_parameters(expectation, {"pattern"}, {"pattern", "mode", "ignore_case"})
        pattern = params["pattern"]
        if not isinstance(pattern, str):
            raise EvaluatorConfigurationError("Evaluator parameter 'pattern' must be a string")
        mode = params.get("mode", "search")
        if not isinstance(mode, str) or mode not in {"search", "match", "fullmatch"}:
            raise EvaluatorConfigurationError("Evaluator parameter 'mode' must be search, match, or fullmatch")
        ignore_case = require_bool(params, "ignore_case", False)
        try:
            compiled = re.compile(pattern, re.IGNORECASE if ignore_case else 0)
        except re.error as exc:
            raise EvaluatorConfigurationError(f"Invalid regular expression: {exc}") from exc
        matched = getattr(compiled, mode)(execution_result.output) is not None
        return self._result(expectation, execution_result, passed=matched, reason=f"Output {'matches' if matched else 'does not match'} the regular expression", expected=pattern, actual=execution_result.output, started=started, metadata={"mode": mode})
