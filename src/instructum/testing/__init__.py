"""Data models for independently authored behavioral specifications."""

from instructum.testing.expectation import Expectation
from instructum.testing.fixture import Fixture
from instructum.testing.scenario import Scenario
from instructum.testing.specification import BehaviorSpecification

__all__ = ["BehaviorSpecification", "BehaviorTestReport", "Expectation", "Fixture", "Scenario", "ScenarioResult", "ScenarioRunner", "ScenarioStatus"]


def __getattr__(name):
    # Keep the base behavioral data models importable without importing the
    # execution/evaluation stack, avoiding a testing <-> evaluation cycle.
    if name == "BehaviorTestReport":
        from instructum.testing.report import BehaviorTestReport
        return BehaviorTestReport
    if name == "ScenarioResult":
        from instructum.testing.result import ScenarioResult
        return ScenarioResult
    if name == "ScenarioRunner":
        from instructum.testing.runner import ScenarioRunner
        return ScenarioRunner
    if name == "ScenarioStatus":
        from instructum.testing.status import ScenarioStatus
        return ScenarioStatus
    raise AttributeError(name)
