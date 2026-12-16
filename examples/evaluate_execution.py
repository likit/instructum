"""Evaluate a simulated document review without calling a model."""

from instructum.evaluation import EvaluatorRegistry
from instructum.execution import ExecutionResult
from instructum.testing import Expectation


registry = EvaluatorRegistry.default()
execution = ExecutionResult.from_dict(
    {
        "execution_id": "demo-execution-001",
        "instruction_id": "INS-DOC-REVIEW",
        "instruction_version": "1.0",
        "instruction_hash": "demo-hash",
        "model": "simulated-model",
        "adapter": "StaticExample",
        "input": "Title: Annual Report\nVersion: 1.0",
        "output": '{"decision":"rejected","missing_fields":["author"]}',
        "started_at": "2026-12-17T10:00:00+00:00",
        "completed_at": "2026-12-17T10:00:01+00:00",
        "duration_ms": 1000.0,
    }
)

expectations = [
    Expectation("The decision must be rejected", id="EXP-1", evaluator="json_field_equals", parameters={"field": "decision", "value": "rejected"}),
    Expectation("The missing author must be identified", id="EXP-2", evaluator="contains", parameters={"text": "author"}),
    Expectation("The response must contain fewer than 50 words", id="EXP-3", evaluator="max_words", parameters={"value": 49}),
    Expectation("The response must contain an approval decision", id="EXP-4", evaluator="contains", parameters={"text": "approved"}),
    Expectation("The explanation should be professional", id="EXP-5"),
    Expectation("An extra evaluator demonstrates configuration errors", id="EXP-6", evaluator="not_registered"),
]

results = registry.evaluate_all(expectations, execution)
print(f"{'ID':<10} {'Evaluator':<22} {'Status':<9} Description")
for expectation, result in zip(expectations, results):
    print(f"{expectation.id:<10} {str(result.evaluator):<22} {result.status.value:<9} {expectation.description}")
    print(f"{'':<43}{result.reason}")
