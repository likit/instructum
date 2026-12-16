from dataclasses import FrozenInstanceError
from datetime import timezone

import pytest

from instructum.evaluation import EvaluationResult, EvaluationStatus, EvaluatorRegistry
from instructum.testing import Expectation


@pytest.mark.parametrize("status", list(EvaluationStatus))
def test_status_helpers_and_result_serialization(make_execution, status):
    execution = make_execution()
    expectation = Expectation("ไทย expected", id="E", evaluator="contains", required=False, parameters={"text": "sample"})
    result = EvaluatorRegistry.default().evaluate(expectation, execution)
    assert result.execution_id == execution.execution_id
    assert result.expectation_id == "E"
    assert result.required is False
    assert result.evaluator_version == "1.0.0"
    assert result.evaluated_at.tzinfo == timezone.utc
    assert result.duration_ms >= 0
    assert EvaluationResult.from_dict(result.to_dict()) == result
    assert EvaluationResult.from_json(result.to_json()) == result
    assert "ไทย" in result.to_json()
    with pytest.raises(FrozenInstanceError):
        result.reason = "changed"


def test_unique_ids_and_snapshot_metadata(make_execution):
    original = {"nested": ["first"]}
    result = EvaluatorRegistry.default().evaluate(
        Expectation("x", evaluator="contains", parameters={"text": "sample", "extra": original}),
        make_execution(),
    )
    original["nested"].append("later")
    assert result.evaluation_id
    assert result.metadata["parameters"]["extra"]["nested"] == ["first"]
    assert "sample output" not in repr(result)
