"""Offline behavioral experiment with deterministic simulated outputs."""

import json
from pathlib import Path

from instructum import Executor, Instruction
from instructum.testing import ScenarioRunner
try:
    from examples.document_review.specification import HERE, specification
except ModuleNotFoundError:  # direct `python examples/behavioral_testing.py`
    from document_review.specification import HERE, specification


class SimulatedReviewAdapter:
    model = "offline-simulated-model"

    def __init__(self):
        self.calls = 0

    def chat(self, messages):
        self.calls += 1
        fixture = messages[1]["content"]
        if not fixture.strip():
            raise RuntimeError("simulated model unavailable for empty input")
        if fixture.startswith("Title: Annual Report") and "Author:" not in fixture:
            return '{"decision":"rejected","missing_fields":["author"]}'
        if fixture.startswith("Title: Annual Report") and "Version:" not in fixture:
            # Deliberately wrong response to demonstrate a behavioral failure.
            return '{"decision":"accepted","missing_fields":["version"]}'
        if fixture.startswith("Author:") and "Title:" not in fixture:
            return '{"decision":"rejected","missing_fields":["title","version","effective_date"]}'
        return '{"decision":"accepted","missing_fields":[]}'


def main():
    instruction = Instruction.from_file(HERE / "instruction.md")
    adapter = SimulatedReviewAdapter()
    report = ScenarioRunner(Executor(adapter)).run(
        instruction, specification, base_dir=HERE, repetitions=1,
        experiment_name="Offline document review",
    )
    print(report.summary())
    print(f"\nSimulated model calls: {adapter.calls}")
    assert report.total_runs == 5
    assert report.successful_executions == 4
    assert report.execution_errors == 1
    assert report.passed_count == 3
    assert report.failed_count == 1
    assert report.error_count == 1
    assert report.expectations_passed == 7
    assert report.expectations_failed == 1
    assert report.expectations_not_attempted == 2
    assert report.scenario_compliance == 0.75
    assert report.scenario_coverage == 0.8
    # JSON and CSV are available explicitly; this demo does not write files.
    restored = type(report).from_json(report.to_json())
    assert restored.to_dict() == report.to_dict()


if __name__ == "__main__":
    main()
