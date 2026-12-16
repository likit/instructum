"""Outcomes of evaluating one expectation."""

from enum import Enum


class EvaluationStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"
    SKIPPED = "skipped"
