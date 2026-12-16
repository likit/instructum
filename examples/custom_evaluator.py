"""Register a custom evaluator using the shared result helper."""

from time import perf_counter

from instructum.evaluation import EvaluationStatus, EvaluatorRegistry
from instructum.evaluation.base import result_for
from instructum.execution import ExecutionResult
from instructum.testing import Expectation


class MinimumCharacterEvaluator:
    name = "min_characters"
    version = "1.0.0"

    def evaluate(self, expectation, execution_result):
        started = perf_counter()
        minimum = expectation.parameters["value"]
        actual = len(execution_result.output)
        passed = actual >= minimum
        return result_for(
            expectation,
            execution_result,
            status=EvaluationStatus.PASS if passed else EvaluationStatus.FAIL,
            reason=f"Output has {actual} characters; minimum is {minimum}",
            expected=minimum,
            actual=actual,
            evaluator=self.name,
            evaluator_version=self.version,
            metadata={"parameters": expectation.parameters},
            started_clock=started,
        )


registry = EvaluatorRegistry.default()
registry.register(MinimumCharacterEvaluator())
execution = ExecutionResult.from_dict({
    "execution_id": "custom-demo", "instruction_id": None, "instruction_version": None,
    "instruction_hash": "demo", "model": "recorded", "adapter": "Saved",
    "input": "", "output": "A sufficiently long answer.",
    "started_at": "2026-12-17T10:00:00+00:00", "completed_at": "2026-12-17T10:00:01+00:00", "duration_ms": 1000,
})
expectation = Expectation("At least 20 characters", evaluator="min_characters", parameters={"value": 20})
print(registry.evaluate(expectation, execution))
