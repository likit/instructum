"""Re-evaluate a previously serialized execution without model access."""

from instructum.evaluation import EvaluatorRegistry
from instructum.execution import ExecutionResult
from instructum.testing import Expectation


saved_result = '{"execution_id":"saved-001","instruction_id":null,"instruction_version":null,"instruction_hash":"abc","model":"historical-model","adapter":"RecordedAdapter","input":"ไทย input","output":"The author field is missing.","started_at":"2026-12-17T10:00:00+00:00","completed_at":"2026-12-17T10:00:01+00:00","duration_ms":1000.0}'
execution = ExecutionResult.from_json(saved_result)
expectations = [
    Expectation("Mention missing author", evaluator="contains", parameters={"text": "author"}),
    Expectation("At most 10 words", evaluator="max_words", parameters={"value": 10}),
]

for result in EvaluatorRegistry.default().evaluate_all(expectations, execution):
    print(result.status.value, result.reason)
