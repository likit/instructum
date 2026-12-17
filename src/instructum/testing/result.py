"""One immutable scenario-fixture-repetition run."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping
from uuid import uuid4

from instructum.evaluation.result import EvaluationResult
from instructum.evaluation.status import EvaluationStatus
from instructum.execution.result import ExecutionResult
from instructum.testing.status import ScenarioStatus


@dataclass(frozen=True, repr=False)
class ScenarioResult:
    run_id: str
    experiment_id: str
    specification_id: str | None
    specification_version: str | None
    scenario_id: str | None
    scenario_name: str
    scenario_index: int
    fixture_id: str | None
    fixture_index: int
    fixture_hash: str | None
    repetition: int
    instruction_id: str | None
    instruction_version: str | None
    instruction_hash: str
    status: ScenarioStatus
    execution_result: ExecutionResult | None
    evaluation_results: tuple[EvaluationResult, ...]
    started_at: datetime
    completed_at: datetime
    duration_ms: float
    error_stage: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    expectations_planned: int = 0
    expectation_refs: tuple[Mapping[str, Any], ...] = field(default_factory=tuple, repr=False)

    def __post_init__(self):
        if not isinstance(self.status, ScenarioStatus):
            object.__setattr__(self, "status", ScenarioStatus(self.status))
        object.__setattr__(self, "evaluation_results", tuple(self.evaluation_results))
        object.__setattr__(self, "expectation_refs", tuple(dict(ref) for ref in self.expectation_refs))
        if self.started_at.tzinfo is None or self.completed_at.tzinfo is None:
            raise ValueError("ScenarioResult timestamps must be timezone-aware")
        if self.repetition < 1 or self.scenario_index < 0 or self.fixture_index < 0:
            raise ValueError("repetition must be one-based and indices must be non-negative")
        if self.duration_ms < 0:
            raise ValueError("duration_ms must be non-negative")

    @property
    def passed(self): return self.status is ScenarioStatus.PASS
    @property
    def failed(self): return self.status is ScenarioStatus.FAIL
    @property
    def inconclusive(self): return self.status is ScenarioStatus.INCONCLUSIVE
    @property
    def errored(self): return self.status is ScenarioStatus.ERROR
    @property
    def expectation_count(self): return self.expectations_planned
    @property
    def passed_count(self): return sum(r.status is EvaluationStatus.PASS for r in self.evaluation_results)
    @property
    def failed_count(self): return sum(r.status is EvaluationStatus.FAIL for r in self.evaluation_results)
    @property
    def error_count(self): return sum(r.status is EvaluationStatus.ERROR for r in self.evaluation_results)
    @property
    def skipped_count(self): return sum(r.status is EvaluationStatus.SKIPPED for r in self.evaluation_results)

    def __repr__(self):
        return (f"ScenarioResult(run_id={self.run_id!r}, scenario_id={self.scenario_id!r}, "
                f"scenario_name={self.scenario_name!r}, fixture_id={self.fixture_id!r}, "
                f"repetition={self.repetition}, status={self.status.value!r}, "
                f"execution_result={'present' if self.execution_result else None!r}, "
                f"evaluation_count={len(self.evaluation_results)}, error_stage={self.error_stage!r})")

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id, "experiment_id": self.experiment_id,
            "specification_id": self.specification_id, "specification_version": self.specification_version,
            "scenario_id": self.scenario_id, "scenario_name": self.scenario_name,
            "scenario_index": self.scenario_index, "fixture_id": self.fixture_id,
            "fixture_index": self.fixture_index, "fixture_hash": self.fixture_hash,
            "repetition": self.repetition, "instruction_id": self.instruction_id,
            "instruction_version": self.instruction_version, "instruction_hash": self.instruction_hash,
            "status": self.status.value,
            "execution_result": self.execution_result.to_dict() if self.execution_result else None,
            "evaluation_results": [r.to_dict() for r in self.evaluation_results],
            "started_at": self.started_at.isoformat(), "completed_at": self.completed_at.isoformat(),
            "duration_ms": self.duration_ms, "error_stage": self.error_stage,
            "error_type": self.error_type, "error_message": self.error_message,
            "expectations_planned": self.expectations_planned,
            "expectation_refs": [dict(ref) for ref in self.expectation_refs],
        }

    def to_json(self): return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data):
        values = dict(data)
        values["status"] = ScenarioStatus(values["status"])
        values["started_at"] = datetime.fromisoformat(values["started_at"])
        values["completed_at"] = datetime.fromisoformat(values["completed_at"])
        values["execution_result"] = ExecutionResult.from_dict(values["execution_result"]) if values.get("execution_result") else None
        values["evaluation_results"] = tuple(EvaluationResult.from_dict(r) for r in values.get("evaluation_results", []))
        values["expectation_refs"] = tuple(values.get("expectation_refs", ()))
        return cls(**values)

    @classmethod
    def from_json(cls, value):
        try: return cls.from_dict(json.loads(value))
        except (TypeError, json.JSONDecodeError) as exc: raise ValueError(f"Invalid scenario result JSON: {exc}") from exc
