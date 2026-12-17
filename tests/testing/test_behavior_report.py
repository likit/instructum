from instructum import Executor, Instruction
from instructum.testing import BehaviorSpecification, Expectation, Fixture, Scenario, ScenarioRunner, BehaviorTestReport


class Adapter:
    model = "report-model"
    timeout = 1
    api_token = "DO_NOT_EXPORT"
    def chat(self, messages): return "ok"


def make_report():
    scenarios = [
        Scenario("passed", id="S1", when=["run"], then=[Expectation("ok", evaluator="exact_match", parameters={"value": "ok"})], fixtures=[Fixture("F", content="input")]),
        Scenario("skipped", id="S2", when=["run"], then=[Expectation("no evaluator")]),
    ]
    return ScenarioRunner(Executor(Adapter())).run(Instruction(id="I", version="2", content="do"), BehaviorSpecification("Spec", id="BS", version="1", scenarios=scenarios, instruction_id="I", metadata={"nested": ["ไทย"]}), repetitions=2)


def test_report_counts_metrics_groups_summary_and_roundtrip():
    report = make_report()
    assert report.scenario_count == 2 and report.total_runs == 4
    assert report.successful_executions == 4 and report.total_expectations == 4
    assert report.passed_count == 2 and report.inconclusive_count == 2
    assert report.scenario_compliance == 1.0 and report.scenario_coverage == 0.5
    assert report.expectation_compliance == 1.0 and report.evaluation_coverage == 0.5
    assert report.by_scenario()["scenario:1:S1"]["passed"] == 2
    assert len(report.by_fixture()) == 2 and len(report.by_repetition()) == 2
    assert report.by_expectation()
    assert report.by_evaluator()
    assert "Scenario detail" in report.summary() and "N/A" in report.summary()
    restored = BehaviorTestReport.from_json(report.to_json())
    assert restored.to_dict() == report.to_dict()
    assert restored.expectation_compliance == report.expectation_compliance
    assert restored.metadata["model_configuration"] == {"timeout": 1}


def test_export_csv_omits_sensitive_execution_text_and_sanitizes_formulas(tmp_path):
    report = ScenarioRunner(Executor(Adapter())).run(
        Instruction(content="do"), BehaviorSpecification("s", scenarios=[Scenario("=SUM(A1)", when=["run"], then=[Expectation("=evil", evaluator="contains", parameters={"text": "ok"})], fixtures=[Fixture("f", content="secret input")])])
    )
    runs = tmp_path / "runs.csv"
    evaluations = tmp_path / "evaluations.csv"
    report.export_runs_csv(runs)
    report.export_evaluations_csv(evaluations)
    run_text, eval_text = runs.read_text(encoding="utf-8"), evaluations.read_text(encoding="utf-8")
    assert "secret input" not in run_text + eval_text
    assert "'=SUM(A1)" in run_text
    assert "'=evil" in eval_text
    assert len(run_text.splitlines()) == 2 and len(eval_text.splitlines()) == 2
