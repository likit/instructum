import pytest

from instructum.evaluation import EvaluationStatus, EvaluatorRegistry
from instructum.testing import Expectation


@pytest.mark.parametrize("evaluator,params,output,expected", [
    ("exact_match", {"value": "APPROVED"}, "APPROVED", EvaluationStatus.PASS),
    ("exact_match", {"value": "APPROVED"}, "approved", EvaluationStatus.FAIL),
    ("exact_match", {"value": "APPROVED", "case_sensitive": False, "strip": True}, " approved ", EvaluationStatus.PASS),
    ("contains", {"text": "ไทย"}, "สวัสดี ภาษาไทย", EvaluationStatus.PASS),
    ("not_contains", {"text": "secret"}, "PUBLIC", EvaluationStatus.PASS),
    ("regex", {"pattern": r"DOC-\d{4}"}, "id DOC-1234", EvaluationStatus.PASS),
    ("regex", {"pattern": "["}, "text", EvaluationStatus.ERROR),
    ("regex", {"pattern": "a", "mode": "invalid"}, "a", EvaluationStatus.ERROR),
    ("max_words", {"value": 2}, "one\n  two", EvaluationStatus.PASS),
    ("max_words", {"value": 1}, "one two", EvaluationStatus.FAIL),
    ("json_field_equals", {"field": "review.decision", "value": "approved"}, '{"review":{"decision":"approved"}}', EvaluationStatus.PASS),
    ("json_field_equals", {"field": "value", "value": True}, '{"value":1}', EvaluationStatus.FAIL),
    ("json_field_equals", {"field": "value", "value": None}, '{"value":null}', EvaluationStatus.PASS),
    ("json_field_equals", {"field": "missing", "value": None}, '{"value":null}', EvaluationStatus.FAIL),
    ("json_field_equals", {"field": "x", "value": 1}, '```json\n{"x":1}\n```', EvaluationStatus.FAIL),
    ("json_field_equals", {"field": "x", "value": 1}, '{"x":1,"x":2}', EvaluationStatus.FAIL),
])
def test_builtin_evaluators(make_execution, evaluator, params, output, expected):
    result = EvaluatorRegistry.default().evaluate(Expectation("check", evaluator=evaluator, parameters=params), make_execution(output))
    assert result.status is expected


@pytest.mark.parametrize("evaluator,params", [
    ("exact_match", {}),
    ("contains", {"text": ""}),
    ("not_contains", {"text": ""}),
    ("max_words", {"value": True}),
    ("max_words", {"value": -1}),
    ("json_field_equals", {"field": "", "value": 1}),
])
def test_invalid_configuration_is_error(make_execution, evaluator, params):
    result = EvaluatorRegistry.default().evaluate(Expectation("check", evaluator=evaluator, parameters=params), make_execution())
    assert result.status is EvaluationStatus.ERROR


def test_malformed_json_is_behavioral_failure(make_execution):
    result = EvaluatorRegistry.default().evaluate(Expectation("json", evaluator="json_field_equals", parameters={"field": "x", "value": 1}), make_execution("not json"))
    assert result.status is EvaluationStatus.FAIL
