"""Aggregated status for one scenario, fixture, and repetition run."""

from enum import Enum


class ScenarioStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    INCONCLUSIVE = "inconclusive"
    ERROR = "error"
