from instructum.evaluation import EvaluationStatus, EvaluatorRegistry
from instructum.evaluation.base import result_for
from instructum.testing import Expectation


class CustomEvaluator:
    name = "custom"
    version = "2.0"

    def evaluate(self, expectation, execution_result):
        from datetime import datetime, timezone
        from time import perf_counter

        started = perf_counter()
        return result_for(expectation, execution_result, status=EvaluationStatus.PASS, reason="custom pass", expected=20, actual=len(execution_result.output), evaluator=self.name, evaluator_version=self.version, started_clock=started)


class BrokenEvaluator:
    name = "broken"
    version = "0.1"

    def evaluate(self, expectation, execution_result):
        raise RuntimeError("sensitive text " + execution_result.input)


def test_registry_lifecycle_independence_and_order(make_execution):
    first, second = EvaluatorRegistry.default(), EvaluatorRegistry.default()
    assert first.list_evaluators() == ["exact_match", "contains", "not_contains", "regex", "max_words", "json_field_equals"]
    custom = CustomEvaluator()
    first.register(custom)
    assert first.is_registered("custom") and not second.is_registered("custom")
    results = first.evaluate_all([
        Expectation("one", id="1", evaluator="custom"),
        Expectation("two", id="2"),
        Expectation("three", id="3", evaluator="unknown"),
    ], make_execution())
    assert [result.expectation_id for result in results] == ["1", "2", "3"]
    assert [result.status for result in results] == [EvaluationStatus.PASS, EvaluationStatus.SKIPPED, EvaluationStatus.ERROR]
    first.unregister("custom")
    assert not first.is_registered("custom")
    assert first.evaluate_all([], make_execution()) == []


def test_duplicate_and_replace_and_broken_evaluator_sanitization(make_execution):
    registry = EvaluatorRegistry()
    registry.register(CustomEvaluator())
    try:
        registry.register(CustomEvaluator())
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate evaluator registration should fail")
    registry.register(BrokenEvaluator())
    result = registry.evaluate(Expectation("broken", evaluator="broken"), make_execution())
    assert result.status is EvaluationStatus.ERROR
    assert "sensitive text" not in result.reason
    registry.register(CustomEvaluator(), replace=True)
    assert registry.get("custom").version == "2.0"
