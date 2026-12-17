# instructum

A Python framework for managing, validating, and executing instructions for humans and AI agents.

## Development setup

Create and activate a virtual environment, then install the package in editable mode:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

The package source lives in `src/instructum/`.

## Instructions

`Instruction` represents one instruction independently of its document format
or any model provider. It stores the original content, optional identifying
fields, source path, and additional metadata. `Instruction.from_file()` selects
a loader by file extension and discovers a sibling `.toml` sidecar when one is
present.

Supported formats are UTF-8 `.txt`, `.md` and `.markdown`, and `.pdf`. PDF
support is optional:

```bash
python -m pip install '.[pdf]'
```

Load each format with the same API:

```python
from instructum import Instruction

plain_text = Instruction.from_file("instructions/review.txt")
markdown = Instruction.from_file("instructions/review.md")
pdf = Instruction.from_file("instructions/review.pdf")
print(pdf.title, pdf.version, pdf.content, pdf.source, pdf.metadata)
```

Markdown files may include TOML front matter, delimited by `+++`. Recognized
fields (`id`, `title`, and `version`) populate the corresponding attributes;
other keys are kept in `metadata`:

```markdown
+++
id = "SOP-001"
title = "Document Review"
version = "1.0"
tags = ["quality", "review"]
+++

# Instructions

Review the document for completeness.
```

For documents you cannot edit, put metadata in a sibling TOML file with the
same stem, such as `SOP-001.toml` next to `SOP-001.pdf`. Nested TOML tables are
preserved. Explicit keyword fields passed to `from_file()` take precedence
over sidecar metadata, which takes precedence over embedded metadata and
loader defaults. For example:

```toml
id = "SOP-001"
title = "Document Review Procedure"
version = "2.1"
status = "approved"
effective_date = "2026-12-01"

[author]
department = "Quality Management"
```

```python
instruction = Instruction.from_file("instructions/SOP-001.pdf", version="2.2")
```

Custom formats can be added by implementing `InstructionLoader` and registering
it with a `LoaderRegistry`:

```python
from pathlib import Path
from instructum import Instruction, InstructionLoader, LoaderRegistry

class CustomLoader(InstructionLoader):
    extensions = frozenset({".custom"})

    def load(self, path: Path) -> Instruction:
        return Instruction(content=path.read_text(encoding="utf-8"), source=str(path))

registry = LoaderRegistry()
registry.register(".custom", CustomLoader())
instruction = registry.load(Path("instructions/example.custom"))
```

PDF text extraction depends on text embedded in the PDF. Scanned pages require
OCR, which is not implemented; pages without extractable text are listed in
`metadata["pages_without_text"]`. A PDF with no extractable text raises
`TextExtractionError`. On Python 3.10, TOML parsing uses the optional `tomli`
compatibility dependency installed by `pip install '.[toml]'`; Python 3.11+
uses the standard library `tomllib`.

## Try with Ollama

Install and start [Ollama](https://ollama.com), then pull a model (for example,
`ollama pull llama3.2`). With the Ollama server running, use the adapter:

```python
from instructum import OllamaAdapter

model = OllamaAdapter(model="llama3.2")
answer = model.chat([
    {"role": "user", "content": "Explain what a Python virtual environment is."}
])
print(answer)
```

The adapter uses Ollama's local `/api/chat` endpoint and Python's standard
library, so it adds no runtime package dependencies. You can pass a different
server URL with `host`, for example `OllamaAdapter("llama3.2", host="http://127.0.0.1:11434")`.

## Execute instructions

`Instruction` holds the instruction text and its metadata. `ModelAdapter` is a
structural protocol for any object with a `model` identifier and a `chat`
method. `Executor` sends a fresh system message containing the instruction and
a user message containing the task input. Each `run()` call is independent;
the executor does not keep conversation history. `ExecutionResult` captures
the successful output and execution metadata.

```python
from instructum import Executor, Instruction, OllamaAdapter

instruction = Instruction.from_file("instructions/summarize.md")
executor = Executor(model=OllamaAdapter(model="llama3.2"))
result = executor.run(instruction, input="The document to summarize...")

print(result.output)
print(result.model, result.instruction_id, result.instruction_version)
print(result.instruction_hash, result.duration_ms)
```

You can implement a custom adapter without inheriting from a base class:

```python
class FakeAdapter:
    model = "fake-model"

    def chat(self, messages):
        # Return the model's response to the supplied role-tagged messages.
        return "Example response"
```

The executor only passes the instruction and input in separate message roles;
that separation alone does not prevent prompt injection in user input. Treat
instruction text as trusted application configuration, and use other controls
appropriate to your application when processing untrusted input.

Successful calls produce an immutable `ExecutionResult` with a unique UUID,
SHA-256 hash of the exact instruction text sent, adapter class, model ID,
timezone-aware UTC timestamps, and elapsed duration. Input and output are
available as fields but redacted in the default `repr`. Results are not saved
automatically. Serialize explicitly with `result.to_dict()` or
`result.to_json()`; restore with `ExecutionResult.from_dict(data)` or
`ExecutionResult.from_json(text)`. These metadata support traceability but do
not guarantee deterministic reproduction of model output. A successful model
response also does not establish that the instruction was followed.

Adapter exceptions are wrapped in `ExecutionError`, chained to the original
exception, and reported with the execution ID and model ID without including
the instruction or input text. Empty or non-string model responses also raise
`ExecutionError`; no result is returned for failed executions.

The examples directory includes a single execution example and a repeated
five-run example. Repeated results remain in memory until the example
explicitly exports them to JSON.

## Behavioral specifications

Instructions describe what an actor is told to do. A behavioral specification
describes what outcomes are expected, independently of a particular
instruction version, model provider, executor, or evaluation strategy. This
separation lets the same scenarios be reused as instructions evolve without
showing expected behavior to the model being tested.

The `instructum.testing` package provides four data models:

- `BehaviorSpecification` groups related scenarios and can be associated with
  an instruction ID without requiring an `Instruction` object.
- `Scenario` describes a case using Given (context), When (triggering action),
  and Then (observable expectations) fields.
- `Expectation` describes one expected behavior, optionally naming a future
  evaluator and its parameters.
- `Fixture` supplies inline text or lazily read UTF-8 text from a file.

Given and When are descriptive data; they are not added to model prompts or
interpreted as executable steps. Fixtures are task inputs and do not become
instructions automatically.

```python
from instructum.testing import BehaviorSpecification, Expectation, Fixture, Scenario

scenario = Scenario(
    id="SC-001",
    name="Document without an author",
    given=["A document without an author"],
    when=["The document is reviewed for completeness"],
    then=[
        Expectation(
            id="EXP-001",
            description="The document should be rejected",
            evaluator="json_field_equals",
            parameters={"field": "decision", "value": "rejected"},
        ),
        Expectation(
            id="EXP-002",
            description="The missing author should be identified",
            evaluator="contains",
            parameters={"text": "author"},
        ),
    ],
    fixtures=[Fixture(id="FIX-001", content="Title: Annual Report\nVersion: 1.0")],
    tags=["validation", "negative"],
)
specification = BehaviorSpecification(
    id="BS-001", name="Document completeness review",
    instruction_id="INS-001", version="1.0", scenarios=[scenario],
)

negative_cases = specification.filter_by_tags(["validation", "negative"])
for case in negative_cases:
    print(case.name, [item.description for item in case.then])

encoded = specification.to_json()
restored = BehaviorSpecification.from_json(encoded)
```

Tag filtering uses exact, case-sensitive tags and requires a scenario to have
**all** requested tags. An empty tag list returns every scenario. Scenario and
expectation order is preserved. Specifications can be serialized using
`to_dict()` or `to_json()` and reconstructed with `from_dict()` or `from_json()`;
fixture file references remain paths and their contents are not read or
serialized automatically. Resolve a fixture explicitly with
`fixture.resolve_content(base_dir=...)`.

The `evaluator` field is an open identifier for evaluation strategies.
Gherkin parsing, broader compliance checking, and LLM or human evaluation are
planned capabilities and are not part of the current implementation. The runnable
`examples/behavior_specification.py` demonstrates five document-review cases
without calling an LLM.

## Evaluate observed behavior

Evaluation is separate from execution: an `Expectation` describes what should
happen, an `ExecutionResult` records what happened, and an evaluator compares
those existing values to create an `EvaluationResult`. You can evaluate a
previously serialized execution without contacting Ollama or another model.

```python
from instructum.evaluation import EvaluatorRegistry
from instructum.execution import ExecutionResult
from instructum.testing import Expectation

execution = ExecutionResult.from_json(saved_execution_json)
expectation = Expectation(
    id="EXP-001",
    description="The document should be rejected",
    evaluator="json_field_equals",
    parameters={"field": "decision", "value": "rejected"},
)
registry = EvaluatorRegistry.default()
evaluation = registry.evaluate(expectation, execution)
print(evaluation.status, evaluation.reason, evaluation.expected, evaluation.actual)
```

The four statuses are `pass` (the expectation was met), `fail` (observed
behavior did not meet it), `error` (evaluation could not be completed), and
`skipped` (no evaluator was specified). An optional expectation that fails is
still `fail`; required status is retained for future aggregation. Unknown
evaluator names and invalid parameters produce `error`, while missing
evaluator names produce `skipped`. No aggregate score or scenario status is
computed.

`EvaluatorRegistry.default()` registers these deterministic evaluators:

| Evaluator | Parameters | Behavior |
| --- | --- | --- |
| `exact_match` | `value` (string), `case_sensitive` (default `true`), `strip` (default `false`) | Compare the full output; case-insensitive mode uses Unicode `casefold()`. |
| `contains` | `text` (non-empty string), `case_sensitive` (default `false`) | Find a literal substring. |
| `not_contains` | `text` (non-empty string), `case_sensitive` (default `false`) | Ensure a literal substring is absent. |
| `regex` | `pattern`, `mode` (`search`, default; `match`; or `fullmatch`), `ignore_case` (default `false`) | Match output with Python regular expressions. Patterns should come from trusted specifications. |
| `max_words` | `value` (non-negative integer) | Count whitespace-separated tokens. This is approximate for Thai and other languages without consistent spaces between words. |
| `json_field_equals` | `field` (dot notation supported), `value` | Parse the complete output as strict JSON and compare the typed field value. |

Each evaluator receives the complete `ExecutionResult`, including input and
output. Built-in evaluators do not mutate it or the expectation. Evaluate a
list independently and in order with `registry.evaluate_all(expectations,
execution_result)`; failures, errors, and skipped expectations do not stop
later evaluations.

Custom evaluators implement `name`, `version`, and `evaluate()`, then register
as instances. Use `result_for()` to build consistent results:

```python
from time import perf_counter
from instructum.evaluation import EvaluationStatus, EvaluatorRegistry
from instructum.evaluation.base import result_for

class MinimumCharacterEvaluator:
    name = "min_characters"
    version = "1.0.0"

    def evaluate(self, expectation, execution_result):
        started = perf_counter()
        minimum = expectation.parameters["value"]
        actual = len(execution_result.output)
        passed = actual >= minimum
        return result_for(
            expectation, execution_result,
            status=EvaluationStatus.PASS if passed else EvaluationStatus.FAIL,
            reason=f"Output has {actual} characters; minimum is {minimum}",
            expected=minimum, actual=actual,
            evaluator=self.name, evaluator_version=self.version,
            started_clock=started,
        )

registry = EvaluatorRegistry.default()
registry.register(MinimumCharacterEvaluator())
```

Duplicate registration raises an error unless `replace=True` is supplied.
Registry instances have independent contents. `EvaluationResult` records the
execution and expectation IDs, evaluator version, status, concise reason,
evidence values, UTC timestamp, duration, and a snapshot of evaluator
parameters. It is immutable and supports `to_dict()`, `to_json()`,
`from_dict()`, and `from_json()`; results are never persisted automatically.
Input and output evidence are hidden in its default representation.

Deterministic evaluation only checks the configured criterion. It cannot
establish broader correctness, professionalism, or instruction compliance
unless a deterministic criterion explicitly captures that property. LLM
judging, human review, scenario runners, and aggregate scores are not
implemented. Runnable offline examples are in `examples/evaluate_execution.py`,
`examples/evaluate_multiple_expectations.py`, and `examples/custom_evaluator.py`.

## Run behavioral experiments

`ScenarioRunner` combines the existing `Instruction`, `BehaviorSpecification`,
`Fixture`, `Executor`, and `EvaluatorRegistry` APIs. One run is one scenario ×
one fixture (or an implicit empty input when no fixture is defined) × one
repetition. It resolves fixture text once before repetitions, executes once per
run, and evaluates every expectation against that same response. Scenario,
fixture, and repetition order is preserved; repetitions are fresh sequential
executions. Expected behavior, scenario text, evaluator parameters, and fixture
IDs are never added to the model messages.

```python
from instructum import Executor, Instruction, OllamaAdapter
from instructum.testing import ScenarioRunner
from examples.document_review.specification import HERE, specification

instruction = Instruction.from_file(HERE / "instruction.md")
report = ScenarioRunner(Executor(OllamaAdapter("llama3.2"))).run(
    instruction, specification, base_dir=HERE, repetitions=2,
    experiment_name="Document review experiment",
)
print(report.summary())
for run in report.failed_runs():
    print(run.scenario_name, run.repetition)
```

A required `FAIL` makes a scenario run fail. If no required expectation fails,
any required `ERROR` or `SKIPPED` makes the result inconclusive. If there are no
required expectations, the result is inconclusive. Otherwise it passes.
Optional expectations are always recorded but do not affect scenario status.
Fixture or execution/orchestration errors produce scenario `ERROR` results and
do not stop later runs.

The report distinguishes compliance from coverage. Scenario compliance is
`PASS / (PASS + FAIL)`; scenario coverage is `(PASS + FAIL) / planned runs`.
Expectation compliance uses assessed passes and failures; evaluation coverage
uses assessed passes and failures divided by all planned expectation
assessments, including those attached to failed executions and unresolved
fixtures. It also exposes required expectation compliance, successful
execution rate, and strict scenario success rate. Undefined ratios are `None`
and display as `N/A`. Results can be grouped using `by_scenario()`,
`by_fixture()`, `by_expectation()`, `by_evaluator()`, and `by_repetition()`.

Reports serialize with `to_json()` and can be reconstructed with
`BehaviorTestReport.from_json()`. The specification hash covers the complete
canonical `BehaviorSpecification.to_dict()` payload (sorted object keys,
compact JSON separators, preserved list order); each resolved fixture has a
separate SHA-256 hash. These hashes support traceability but do not guarantee
reproduction of model responses. Full JSON reports contain model inputs and
outputs and may contain sensitive data. Explicit `export_runs_csv(path)` and
`export_evaluations_csv(path)` calls write UTF-8 CSV without raw inputs,
outputs, or detailed evidence by default; text cells are escaped against
spreadsheet formula injection. No files are written automatically.

Try the offline demonstration, which uses deterministic fake responses and
checks its report statistics:

```bash
PYTHONPATH=src python examples/behavioral_testing.py
```

Run the Ollama experiment with configurable model and repetition count:

```bash
PYTHONPATH=src python examples/behavioral_testing_ollama.py --model llama3.2 --repetitions 2
```

Optional explicit exports are available through `--export-json`,
`--export-runs-csv`, and `--export-evaluations-csv` arguments. Repeated model
executions are not guaranteed to be statistically independent; identical
inputs can yield identical outputs depending on model settings. Deterministic
evaluators check only the configured criteria, so passing tests do not
establish universal instruction compliance. Given and When steps remain
descriptive. Aggregate expectation metrics can give more weight to scenarios
with more fixtures or expectations. Experiment metadata supports traceability,
not exact reproduction of model behavior.
