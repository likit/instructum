"""Small dependency-free metrics used by behavioral reports."""

from instructum.evaluation.status import EvaluationStatus
from instructum.testing.status import ScenarioStatus


def ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def determine_scenario_status(evaluation_results, *, execution_failed: bool = False) -> ScenarioStatus:
    """Aggregate required expectations; optional outcomes do not affect status."""
    if execution_failed:
        return ScenarioStatus.ERROR
    required = [result for result in evaluation_results if result.required]
    if any(result.status is EvaluationStatus.FAIL for result in required):
        return ScenarioStatus.FAIL
    if not required:
        return ScenarioStatus.INCONCLUSIVE
    if any(result.status in {EvaluationStatus.ERROR, EvaluationStatus.SKIPPED} for result in required):
        return ScenarioStatus.INCONCLUSIVE
    return ScenarioStatus.PASS
