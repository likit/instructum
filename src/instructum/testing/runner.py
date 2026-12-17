"""Sequential orchestration of scenarios, fixtures, executions, and evaluations."""

from __future__ import annotations

import hashlib
import json
import re
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from instructum import __version__
from instructum.evaluation import EvaluatorRegistry
from instructum.evaluation.registry import EvaluatorRegistry as RegistryType
from instructum.exceptions import ScenarioRunError
from instructum.execution.executor import Executor
from instructum.instruction import Instruction
from instructum.testing.metrics import determine_scenario_status
from instructum.testing.report import BehaviorTestReport
from instructum.testing.result import ScenarioResult
from instructum.testing.specification import BehaviorSpecification


_SECRET_KEY = re.compile(r"secret|token|password|credential|api.?key|authorization|auth", re.I)


def _safe_model_config(model):
    config = {}
    values = dict(getattr(type(model), "__dict__", {}))
    values.update(getattr(model, "__dict__", {}))
    for key, value in values.items():
        if key.startswith("_") or _SECRET_KEY.search(key) or key == "model":
            continue
        if value is None or isinstance(value, (str, int, float, bool)):
            config[key] = value
    return config


class ScenarioRunner:
    def __init__(self, executor: Executor, evaluators: EvaluatorRegistry | None = None):
        if not isinstance(executor, Executor):
            raise TypeError("executor must be an Executor")
        if evaluators is not None and not isinstance(evaluators, RegistryType):
            raise TypeError("evaluators must be an EvaluatorRegistry")
        self.executor = executor
        self.evaluators = evaluators if evaluators is not None else EvaluatorRegistry.default()

    def run(self, instruction: Instruction, specification: BehaviorSpecification, *, repetitions: int = 1,
            base_dir: Path | str | None = None, tags: list[str] | None = None,
            experiment_name: str | None = None) -> BehaviorTestReport:
        if not isinstance(instruction, Instruction):
            raise TypeError("instruction must be an Instruction")
        if not isinstance(instruction.content, str) or not instruction.content.strip():
            raise ScenarioRunError("instruction content must be a non-empty string")
        if not isinstance(specification, BehaviorSpecification):
            raise TypeError("specification must be a BehaviorSpecification")
        if isinstance(repetitions, bool) or not isinstance(repetitions, int) or repetitions < 1:
            raise ValueError("repetitions must be an integer greater than or equal to one")
        if not specification.scenarios:
            raise ScenarioRunError("behavior specification has no scenarios")
        if specification.instruction_id is not None and instruction.id is not None and specification.instruction_id != instruction.id:
            raise ScenarioRunError("instruction ID does not match behavior specification instruction_id")
        if experiment_name is not None and not isinstance(experiment_name, str):
            raise TypeError("experiment_name must be a string or None")
        instruction_snapshot = Instruction(
            content=instruction.content, id=instruction.id, title=instruction.title,
            version=instruction.version, source=instruction.source, metadata=deepcopy(instruction.metadata),
        )
        specification_snapshot = BehaviorSpecification.from_dict(specification.to_dict())
        selected = specification_snapshot.filter_by_tags(tags or [])
        if not selected:
            raise ScenarioRunError("tag selection did not match any scenarios")

        experiment_id = str(uuid4())
        wall_start = datetime.now(timezone.utc)
        clock_start = time.perf_counter()
        instruction_hash = hashlib.sha256(instruction_snapshot.content.encode("utf-8")).hexdigest()
        specification_payload = json.dumps(specification_snapshot.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        specification_hash = hashlib.sha256(specification_payload.encode("utf-8")).hexdigest()
        model_adapter = self.executor.model
        model_name = model_adapter.model
        adapter_name = type(model_adapter).__name__
        model_config = _safe_model_config(model_adapter)
        plans = []
        for scenario_index, scenario in enumerate(selected, start=1):
            fixtures = list(scenario.fixtures) if scenario.fixtures else [None]
            for fixture_index, fixture in enumerate(fixtures, start=1):
                try:
                    content = fixture.resolve_content(base_dir) if fixture is not None else ""
                    fixture_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
                    plans.append((scenario_index, scenario, fixture_index, fixture, content, fixture_hash, None))
                except Exception as exc:
                    if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                        raise
                    plans.append((scenario_index, scenario, fixture_index, fixture, None, None, exc))

        results = []
        for scenario_index, scenario, fixture_index, fixture, content, fixture_hash, fixture_error in plans:
            for repetition in range(1, repetitions + 1):
                run_started_at = datetime.now(timezone.utc)
                run_clock = time.perf_counter()
                evaluations = ()
                execution = None
                error_stage = error_type = error_message = None
                if fixture_error is not None:
                    error_stage, error_type = "fixture", type(fixture_error).__name__
                    error_message = str(fixture_error)[:500]
                else:
                    try:
                        execution = self.executor.run(instruction_snapshot, content)
                        evaluations = tuple(self.evaluators.evaluate_all(scenario.then, execution))
                    except Exception as exc:
                        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                            raise
                        error_stage = "execution" if execution is None else "orchestration"
                        error_type = type(exc).__name__
                        error_message = f"{error_stage.capitalize()} failed ({error_type})"
                status = determine_scenario_status(evaluations, execution_failed=error_stage is not None)
                completed_at = datetime.now(timezone.utc)
                refs = tuple({"index": i, "id": e.id, "description": e.description, "required": e.required, "evaluator": e.evaluator} for i, e in enumerate(scenario.then))
                results.append(ScenarioResult(
                    run_id=str(uuid4()), experiment_id=experiment_id,
                    specification_id=specification_snapshot.id, specification_version=specification_snapshot.version,
                    scenario_id=scenario.id, scenario_name=scenario.name, scenario_index=scenario_index,
                    fixture_id=fixture.id if fixture else None, fixture_index=fixture_index,
                    fixture_hash=fixture_hash, repetition=repetition,
                    instruction_id=instruction_snapshot.id, instruction_version=instruction_snapshot.version,
                    instruction_hash=instruction_hash, status=status, execution_result=execution,
                    evaluation_results=evaluations, started_at=run_started_at, completed_at=completed_at,
                    duration_ms=max(0.0, (time.perf_counter() - run_clock) * 1000),
                    error_stage=error_stage, error_type=error_type, error_message=error_message,
                    expectations_planned=len(scenario.then), expectation_refs=refs,
                ))

        completed_at = datetime.now(timezone.utc)
        used_names = []
        for scenario in selected:
            for expectation in scenario.then:
                if expectation.evaluator and expectation.evaluator not in used_names:
                    used_names.append(expectation.evaluator)
        evaluator_config = [
            {"name": name, "version": self.evaluators.get(name).version if self.evaluators.is_registered(name) else None}
            for name in used_names
        ]
        metadata = {"instructum_version": __version__, "evaluator_versions": evaluator_config,
                    "model_configuration": model_config}
        return BehaviorTestReport(
            experiment_id=experiment_id, experiment_name=experiment_name,
            instruction_id=instruction_snapshot.id, instruction_version=instruction_snapshot.version,
            instruction_hash=instruction_hash, specification_id=specification_snapshot.id,
            specification_name=specification_snapshot.name, specification_version=specification_snapshot.version,
            specification_hash=specification_hash, model=model_name,
            adapter=adapter_name, repetitions=repetitions,
            selected_tags=tuple(tags or ()), started_at=wall_start, completed_at=completed_at,
            duration_ms=max(0.0, (time.perf_counter() - clock_start) * 1000),
            results=tuple(results), metadata=metadata, planned_scenario_count=len(selected),
        )
