"""Run the document review experiment with Ollama."""

import argparse
from pathlib import Path

from instructum import Executor, Instruction, OllamaAdapter
from instructum.testing import ScenarioRunner
try:
    from examples.document_review.specification import HERE, specification
except ModuleNotFoundError:  # direct `python examples/behavioral_testing_ollama.py`
    from document_review.specification import HERE, specification


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="llama3.2", help="Ollama model name")
    parser.add_argument("--repetitions", type=int, default=2, help="independent executions per fixture")
    parser.add_argument("--export-json", type=Path)
    parser.add_argument("--export-runs-csv", type=Path)
    parser.add_argument("--export-evaluations-csv", type=Path)
    args = parser.parse_args()

    instruction = Instruction.from_file(HERE / "instruction.md")
    runner = ScenarioRunner(Executor(OllamaAdapter(args.model)))
    report = runner.run(instruction, specification, base_dir=HERE, repetitions=args.repetitions,
                        experiment_name="Document review with Ollama")
    print(report.summary())
    if args.export_json:
        args.export_json.write_text(report.to_json(), encoding="utf-8")
    if args.export_runs_csv:
        report.export_runs_csv(args.export_runs_csv)
    if args.export_evaluations_csv:
        report.export_evaluations_csv(args.export_evaluations_csv)


if __name__ == "__main__":
    main()
