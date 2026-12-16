from instructum import Executor, Instruction
from instructum.evaluation import EvaluationStatus, EvaluatorRegistry
from instructum.execution import ExecutionResult
from instructum.testing import Expectation


class ReviewAdapter:
    model = "fake-review"

    def chat(self, messages):
        return '{"decision":"rejected","missing_fields":["author"]}'


def test_execute_then_evaluate_and_evaluate_serialized_result():
    execution = Executor(ReviewAdapter()).run(Instruction(content="Review the document"), "Title only")
    expectation = Expectation("reject missing author", evaluator="json_field_equals", parameters={"field": "decision", "value": "rejected"})
    registry = EvaluatorRegistry.default()
    evaluated = registry.evaluate(expectation, execution)
    restored_execution = ExecutionResult.from_json(execution.to_json())
    replayed = registry.evaluate(expectation, restored_execution)
    assert evaluated.status is EvaluationStatus.PASS
    assert replayed.status is EvaluationStatus.PASS
    assert replayed.execution_id == execution.execution_id
