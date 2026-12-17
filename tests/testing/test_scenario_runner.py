import pytest

from instructum import Executor, Instruction
from instructum.exceptions import ScenarioRunError
from instructum.evaluation import EvaluatorRegistry
from instructum.testing import BehaviorSpecification, Expectation, Fixture, Scenario, ScenarioRunner


class CountingAdapter:
    model = "counting"

    def __init__(self): self.calls = []
    def chat(self, messages):
        self.calls.append(messages)
        return '{"ok":true}'


def make_scenario(name, sid, fixtures=3, expectations=5):
    return Scenario(name=name, id=sid, when=["process"], tags=["selected"],
                    then=[Expectation(f"expectation sentinel {i}", id=f"E{i}", evaluator="json_field_equals", parameters={"field": "ok", "value": True, "secret": "not sent"}) for i in range(expectations)],
                    fixtures=[Fixture(f"{sid}-F{i}", content=f"fixture {sid} {i}") for i in range(fixtures)])


def test_run_count_order_repetitions_and_information_isolation():
    adapter = CountingAdapter()
    instruction = Instruction(id="I", content="instruction sentinel")
    scenarios = [make_scenario("scenario sentinel A", "A"), make_scenario("scenario sentinel B", "B")]
    spec = BehaviorSpecification("Spec", scenarios=scenarios, metadata={"do not send": "secret"})
    report = ScenarioRunner(Executor(adapter), EvaluatorRegistry.default()).run(instruction, spec, repetitions=4, tags=["selected"])
    assert adapter.calls.__len__() == 24
    assert report.total_runs == 24
    assert sum(len(run.evaluation_results) for run in report.results) == 120
    assert report.results[0].scenario_id == "A" and report.results[0].fixture_id == "A-F0" and report.results[0].repetition == 1
    assert report.results[3].fixture_id == "A-F0" and report.results[3].repetition == 4
    assert report.results[4].fixture_id == "A-F1"
    assert all(call == [{"role": "system", "content": "instruction sentinel"}, {"role": "user", "content": call[1]["content"]}] for call in adapter.calls)
    serialized_calls = repr(adapter.calls)
    for sentinel in ("expectation sentinel", "scenario sentinel", "not sent", "A-F0", "do not send"):
        assert sentinel not in serialized_calls


def test_implicit_empty_fixture_external_fixture_and_errors_continue(tmp_path):
    class SometimesFails(CountingAdapter):
        def chat(self, messages):
            self.calls.append(messages)
            if messages[1]["content"] == "fail": raise RuntimeError("adapter secret content")
            return '{"ok":true}'

    external = tmp_path / "fixture.txt"
    external.write_text("ภาษาไทย", encoding="utf-8")
    scenarios = [
        Scenario("implicit", when=["act"], then=[Expectation("ok", evaluator="json_field_equals", parameters={"field": "ok", "value": True})]),
        Scenario("missing", when=["act"], then=[Expectation("ok", evaluator="json_field_equals", parameters={"field": "ok", "value": True})], fixtures=[Fixture("broken", path="missing.txt")]),
        Scenario("mixed", when=["act"], then=[Expectation("ok", evaluator="json_field_equals", parameters={"field": "ok", "value": True})], fixtures=[Fixture("fail", content="fail"), Fixture("external", path="fixture.txt")]),
    ]
    report = ScenarioRunner(Executor(SometimesFails())).run(Instruction(content="do"), BehaviorSpecification("spec", scenarios=scenarios), repetitions=2, base_dir=tmp_path)
    assert report.total_runs == 8
    assert report.fixture_errors == 2
    assert report.execution_errors == 2
    assert report.successful_executions == 4
    assert report.results[0].fixture_id is None and report.results[0].fixture_hash
    assert report.results[-1].execution_result.input == "ภาษาไทย"
    assert report.results[2].error_stage == "fixture"
    assert report.results[4].error_stage == "execution"


@pytest.mark.parametrize("repetitions", [0, -1, True, 1.5, "2"])
def test_invalid_repetitions(repetitions):
    spec = BehaviorSpecification("s", scenarios=[Scenario("c", when=["do"], then=[Expectation("yes")])])
    with pytest.raises(ValueError):
        ScenarioRunner(Executor(CountingAdapter())).run(Instruction(content="i"), spec, repetitions=repetitions)


def test_rejects_empty_spec_mismatched_instruction_and_empty_tags():
    runner = ScenarioRunner(Executor(CountingAdapter()))
    instruction = Instruction(id="I1", content="do")
    with pytest.raises(ScenarioRunError, match="no scenarios"):
        runner.run(instruction, BehaviorSpecification("empty"))
    spec = BehaviorSpecification("s", instruction_id="I2", scenarios=[Scenario("c", when=["do"], then=[Expectation("yes")])])
    with pytest.raises(ScenarioRunError, match="does not match"):
        runner.run(instruction, spec)
    with pytest.raises(ScenarioRunError, match="did not match"):
        runner.run(Instruction(content="x"), BehaviorSpecification("s", scenarios=spec.scenarios), tags=["absent"])


def test_original_instruction_and_specification_mutations_do_not_change_experiment():
    instruction = Instruction(content="stable instruction")
    expectation = Expectation("stable expectation", evaluator="exact_match", parameters={"value": "ok"})
    scenario = Scenario("stable scenario", when=["run"], then=[expectation], fixtures=[Fixture("f", content="stable input")])
    specification = BehaviorSpecification("stable spec", scenarios=[scenario])

    class MutatingAdapter:
        model = "mutator"
        calls = 0
        requests = []
        def chat(self, messages):
            self.calls += 1
            self.requests.append(messages)
            if self.calls == 1:
                instruction.content = "mutated instruction"
                expectation.description = "mutated expectation"
                expectation.parameters["value"] = "changed"
                scenario.fixtures[0].content = "mutated fixture"
            return "ok"

    adapter = MutatingAdapter()
    report = ScenarioRunner(Executor(adapter)).run(instruction, specification, repetitions=2)
    assert [call[0]["content"] for call in adapter.requests] == ["stable instruction", "stable instruction"]
    assert [result.execution_result.input for result in report.results] == ["stable input", "stable input"]
    assert all(result.execution_result.instruction_hash == report.instruction_hash for result in report.results)
    assert report.results[1].evaluation_results[0].expectation_description == "stable expectation"
