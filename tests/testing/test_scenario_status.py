from types import SimpleNamespace

import pytest

from instructum.evaluation import EvaluationStatus
from instructum.testing import ScenarioStatus
from instructum.testing.metrics import determine_scenario_status


def result(status, required=True): return SimpleNamespace(status=status, required=required)


@pytest.mark.parametrize("evaluations,execution_failed,expected", [
    ([result(EvaluationStatus.PASS), result(EvaluationStatus.PASS), result(EvaluationStatus.FAIL, False)], False, ScenarioStatus.PASS),
    ([result(EvaluationStatus.PASS), result(EvaluationStatus.FAIL)], False, ScenarioStatus.FAIL),
    ([result(EvaluationStatus.FAIL), result(EvaluationStatus.ERROR)], False, ScenarioStatus.FAIL),
    ([result(EvaluationStatus.PASS), result(EvaluationStatus.SKIPPED)], False, ScenarioStatus.INCONCLUSIVE),
    ([result(EvaluationStatus.PASS), result(EvaluationStatus.ERROR)], False, ScenarioStatus.INCONCLUSIVE),
    ([result(EvaluationStatus.PASS, False)], False, ScenarioStatus.INCONCLUSIVE),
    ([result(EvaluationStatus.PASS)], True, ScenarioStatus.ERROR),
])
def test_status_aggregation(evaluations, execution_failed, expected):
    assert determine_scenario_status(evaluations, execution_failed=execution_failed) is expected
