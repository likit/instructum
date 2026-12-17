"""Experiment report, analysis, serialization, and explicit CSV exports."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

from instructum.evaluation.status import EvaluationStatus
from instructum.testing.metrics import ratio
from instructum.testing.result import ScenarioResult
from instructum.testing.status import ScenarioStatus


def _rate(value):
    return "N/A" if value is None else f"{value:.2%}"


def _safe_cell(value):
    if value is None:
        return ""
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


@dataclass(frozen=True, repr=False)
class BehaviorTestReport:
    experiment_id: str
    experiment_name: str | None
    instruction_id: str | None
    instruction_version: str | None
    instruction_hash: str
    specification_id: str | None
    specification_name: str
    specification_version: str | None
    specification_hash: str
    model: str
    adapter: str
    repetitions: int
    selected_tags: tuple[str, ...]
    started_at: datetime
    completed_at: datetime
    duration_ms: float
    results: tuple[ScenarioResult, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False)
    planned_scenario_count: int = 0

    def __post_init__(self):
        object.__setattr__(self, "results", tuple(self.results))
        object.__setattr__(self, "selected_tags", tuple(self.selected_tags))
        object.__setattr__(self, "metadata", deepcopy(dict(self.metadata)))
        if self.started_at.tzinfo is None or self.completed_at.tzinfo is None:
            raise ValueError("report timestamps must be timezone-aware")

    def __repr__(self):
        return f"BehaviorTestReport(experiment_id={self.experiment_id!r}, specification_id={self.specification_id!r}, model={self.model!r}, total_runs={self.total_runs})"

    @property
    def scenario_count(self): return self.planned_scenario_count
    @property
    def total_runs(self): return len(self.results)
    @property
    def successful_executions(self): return sum(r.execution_result is not None for r in self.results)
    @property
    def execution_errors(self): return sum(r.error_stage == "execution" for r in self.results)
    @property
    def fixture_errors(self): return sum(r.error_stage == "fixture" for r in self.results)
    @property
    def total_expectations(self): return sum(r.expectations_planned for r in self.results)
    @property
    def planned_expectation_assessments(self): return self.total_expectations
    @property
    def passed_count(self): return sum(r.status is ScenarioStatus.PASS for r in self.results)
    @property
    def failed_count(self): return sum(r.status is ScenarioStatus.FAIL for r in self.results)
    @property
    def inconclusive_count(self): return sum(r.status is ScenarioStatus.INCONCLUSIVE for r in self.results)
    @property
    def error_count(self): return sum(r.status is ScenarioStatus.ERROR for r in self.results)
    @property
    def expectations_passed(self): return sum(r.status is EvaluationStatus.PASS for run in self.results for r in run.evaluation_results)
    @property
    def expectations_failed(self): return sum(r.status is EvaluationStatus.FAIL for run in self.results for r in run.evaluation_results)
    @property
    def expectations_skipped(self): return sum(r.status is EvaluationStatus.SKIPPED for run in self.results for r in run.evaluation_results)
    @property
    def expectations_errored(self): return sum(r.status is EvaluationStatus.ERROR for run in self.results for r in run.evaluation_results)
    @property
    def expectations_assessed(self): return self.expectations_passed + self.expectations_failed
    @property
    def expectations_not_attempted(self): return max(0, self.total_expectations - sum(len(r.evaluation_results) for r in self.results))
    @property
    def scenario_compliance(self): return ratio(self.passed_count, self.passed_count + self.failed_count)
    @property
    def expectation_compliance(self): return ratio(self.expectations_passed, self.expectations_passed + self.expectations_failed)
    @property
    def required_expectation_compliance(self):
        passed = failed = 0
        for run in self.results:
            for index, ref in enumerate(run.expectation_refs):
                if ref.get("required") and index < len(run.evaluation_results):
                    result = run.evaluation_results[index]
                    passed += result.status is EvaluationStatus.PASS
                    failed += result.status is EvaluationStatus.FAIL
        return ratio(passed, passed + failed)
    @property
    def evaluation_coverage(self): return ratio(self.expectations_assessed, self.total_expectations)
    @property
    def scenario_coverage(self): return ratio(self.passed_count + self.failed_count, self.total_runs)
    @property
    def successful_execution_rate(self): return ratio(self.successful_executions, self.total_runs)
    @property
    def strict_scenario_success_rate(self): return ratio(self.passed_count, self.total_runs)

    def get_scenario_results(self, scenario_id: str):
        return [r for r in self.results if r.scenario_id == scenario_id]
    def failed_runs(self): return [r for r in self.results if r.failed]
    def inconclusive_runs(self): return [r for r in self.results if r.inconclusive]
    def error_runs(self): return [r for r in self.results if r.errored]

    def _groups(self, keyfn):
        groups = defaultdict(list)
        for run in self.results:
            for key in keyfn(run): groups[key].append(run)
        return {key: self._group_stats(runs) for key, runs in groups.items()}

    @staticmethod
    def _group_stats(runs):
        passed = sum(r.status is ScenarioStatus.PASS for r in runs)
        failed = sum(r.status is ScenarioStatus.FAIL for r in runs)
        assessed = sum(r.passed_count + r.failed_count for r in runs)
        planned = sum(r.expectations_planned for r in runs)
        return {"total_runs": len(runs), "passed": passed, "failed": failed,
                "inconclusive": sum(r.inconclusive for r in runs), "errors": sum(r.errored for r in runs),
                "expectations_passed": sum(r.passed_count for r in runs),
                "expectations_failed": sum(r.failed_count for r in runs),
                "expectations_skipped": sum(r.skipped_count for r in runs),
                "expectations_errored": sum(r.error_count for r in runs),
                "compliance": ratio(passed, passed + failed),
                "coverage": ratio(passed + failed, len(runs)),
                "evaluation_coverage": ratio(assessed, planned)}

    def by_scenario(self): return self._groups(lambda r: [f"scenario:{r.scenario_index}:{r.scenario_id or ''}"])
    def by_fixture(self): return self._groups(lambda r: [f"scenario:{r.scenario_index}:fixture:{r.fixture_index}:{r.fixture_id or ''}"])
    def by_repetition(self): return self._groups(lambda r: [f"repetition:{r.repetition}"])

    def by_expectation(self):
        groups = {}
        for run in self.results:
            for index, ref in enumerate(run.expectation_refs):
                key = f"scenario:{run.scenario_index}:expectation:{index}:{ref.get('id') or ''}"
                result = run.evaluation_results[index] if index < len(run.evaluation_results) else None
                bucket = groups.setdefault(key, {"description": ref.get("description"), "evaluator": ref.get("evaluator"), "required": ref.get("required", True), "planned": 0, "pass": 0, "fail": 0, "error": 0, "skipped": 0, "not_attempted": 0})
                bucket["planned"] += 1
                if result is None: bucket["not_attempted"] += 1
                else: bucket[result.status.value] += 1
        for bucket in groups.values():
            bucket["compliance"] = ratio(bucket["pass"], bucket["pass"] + bucket["fail"])
            bucket["coverage"] = ratio(bucket["pass"] + bucket["fail"], bucket["planned"])
        return groups

    def by_evaluator(self):
        groups = {}
        for run in self.results:
            for index, ref in enumerate(run.expectation_refs):
                name = ref.get("evaluator") or "(skipped: no evaluator)"
                bucket = groups.setdefault(name, {"planned": 0, "pass": 0, "fail": 0, "error": 0, "skipped": 0, "not_attempted": 0})
                bucket["planned"] += 1
                result = run.evaluation_results[index] if index < len(run.evaluation_results) else None
                if result is None: bucket["not_attempted"] += 1
                else: bucket[result.status.value] += 1
        for bucket in groups.values():
            bucket["compliance"] = ratio(bucket["pass"], bucket["pass"] + bucket["fail"])
            bucket["coverage"] = ratio(bucket["pass"] + bucket["fail"], bucket["planned"])
        return groups

    def summary(self):
        lines = ["Instructum Behavioral Test Report", "", f"Experiment: {self.experiment_name or self.experiment_id}",
                 f"Instruction: {self.instruction_id or 'N/A'} {('v' + self.instruction_version) if self.instruction_version else ''}".rstrip(),
                 f"Specification: {self.specification_id or 'N/A'} {('v' + self.specification_version) if self.specification_version else ''}".rstrip(),
                 f"Model: {self.model}", f"Scenarios: {self.scenario_count}", f"Repetitions: {self.repetitions}", f"Total runs: {self.total_runs}", "",
                 "Scenario results", f"Passed:         {self.passed_count}", f"Failed:         {self.failed_count}",
                 f"Inconclusive:   {self.inconclusive_count}", f"Errors:         {self.error_count}", "",
                 f"Scenario compliance:       {_rate(self.scenario_compliance)}", f"Scenario coverage:         {_rate(self.scenario_coverage)}",
                 f"Strict success rate:       {_rate(self.strict_scenario_success_rate)}", f"Successful execution rate: {_rate(self.successful_execution_rate)}", "",
                 "Evaluation results", f"Passed:        {self.expectations_passed}", f"Failed:        {self.expectations_failed}",
                 f"Skipped:       {self.expectations_skipped}", f"Errors:        {self.expectations_errored}", f"Not attempted: {self.expectations_not_attempted}", "",
                 f"Expectation compliance:          {_rate(self.expectation_compliance)}", f"Required expectation compliance: {_rate(self.required_expectation_compliance)}",
                 f"Evaluation coverage:             {_rate(self.evaluation_coverage)}", "", "Scenario detail", "Name | Runs | Passed | Failed | Inconclusive | Errors | Compliance | Coverage"]
        for key, values in self.by_scenario().items():
            idx = int(key.split(":")[1])
            name = next((r.scenario_name for r in self.results if r.scenario_index == idx), key)
            lines.append(f"{name} | {values['total_runs']} | {values['passed']} | {values['failed']} | {values['inconclusive']} | {values['errors']} | {_rate(values['compliance'])} | {_rate(values['coverage'])}")
        return "\n".join(lines)

    def to_dict(self):
        return {"experiment_id": self.experiment_id, "experiment_name": self.experiment_name,
                "instruction_id": self.instruction_id, "instruction_version": self.instruction_version,
                "instruction_hash": self.instruction_hash, "specification_id": self.specification_id,
                "specification_name": self.specification_name, "specification_version": self.specification_version,
                "specification_hash": self.specification_hash, "model": self.model, "adapter": self.adapter,
                "repetitions": self.repetitions, "selected_tags": list(self.selected_tags),
                "started_at": self.started_at.isoformat(), "completed_at": self.completed_at.isoformat(),
                "duration_ms": self.duration_ms, "results": [r.to_dict() for r in self.results],
                "metadata": deepcopy(dict(self.metadata)), "planned_scenario_count": self.planned_scenario_count}

    def to_json(self): return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data):
        values = dict(data)
        values["started_at"] = datetime.fromisoformat(values["started_at"])
        values["completed_at"] = datetime.fromisoformat(values["completed_at"])
        values["selected_tags"] = tuple(values["selected_tags"])
        values["results"] = tuple(ScenarioResult.from_dict(r) for r in values["results"])
        return cls(**values)

    @classmethod
    def from_json(cls, value):
        try: return cls.from_dict(json.loads(value))
        except (TypeError, json.JSONDecodeError) as exc: raise ValueError(f"Invalid behavior report JSON: {exc}") from exc

    def export_runs_csv(self, path):
        fields = ["experiment_id", "run_id", "instruction_id", "instruction_version", "instruction_hash", "specification_id", "specification_version", "specification_hash", "scenario_index", "scenario_id", "scenario_name", "fixture_index", "fixture_id", "fixture_hash", "repetition", "model", "adapter", "status", "execution_id", "execution_duration_ms", "duration_ms", "expectations_passed", "expectations_failed", "expectations_skipped", "expectations_errored", "expectations_not_attempted", "error_stage", "error_type"]
        with Path(path).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for r in self.results:
                row = {"experiment_id": self.experiment_id, "run_id": r.run_id, "instruction_id": r.instruction_id, "instruction_version": r.instruction_version, "instruction_hash": r.instruction_hash, "specification_id": r.specification_id, "specification_version": r.specification_version, "specification_hash": self.specification_hash, "scenario_index": r.scenario_index, "scenario_id": r.scenario_id, "scenario_name": r.scenario_name, "fixture_index": r.fixture_index, "fixture_id": r.fixture_id, "fixture_hash": r.fixture_hash, "repetition": r.repetition, "model": self.model, "adapter": self.adapter, "status": r.status.value, "execution_id": r.execution_result.execution_id if r.execution_result else None, "execution_duration_ms": r.execution_result.duration_ms if r.execution_result else None, "duration_ms": r.duration_ms, "expectations_passed": r.passed_count, "expectations_failed": r.failed_count, "expectations_skipped": r.skipped_count, "expectations_errored": r.error_count, "expectations_not_attempted": max(0, r.expectations_planned-len(r.evaluation_results)), "error_stage": r.error_stage, "error_type": r.error_type}
                writer.writerow({k: _safe_cell(v) for k, v in row.items()})

    def export_evaluations_csv(self, path):
        fields = ["experiment_id", "run_id", "execution_id", "scenario_index", "scenario_id", "fixture_index", "fixture_id", "repetition", "expectation_index", "expectation_id", "expectation_description", "required", "evaluator", "evaluator_version", "status", "duration_ms"]
        with Path(path).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for run in self.results:
                for index, ev in enumerate(run.evaluation_results):
                    ref = run.expectation_refs[index] if index < len(run.expectation_refs) else {}
                    row = {"experiment_id": self.experiment_id, "run_id": run.run_id, "execution_id": run.execution_result.execution_id if run.execution_result else None, "scenario_index": run.scenario_index, "scenario_id": run.scenario_id, "fixture_index": run.fixture_index, "fixture_id": run.fixture_id, "repetition": run.repetition, "expectation_index": index, "expectation_id": ev.expectation_id, "expectation_description": ev.expectation_description, "required": ev.required, "evaluator": ev.evaluator, "evaluator_version": ev.evaluator_version, "status": ev.status.value, "duration_ms": ev.duration_ms}
                    writer.writerow({k: _safe_cell(v) for k, v in row.items()})
