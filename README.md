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

The `evaluator` field is an open identifier for future evaluation strategies;
no evaluator is implemented yet. Scenario execution, Gherkin parsing,
compliance checking, and LLM or human evaluation are planned capabilities and
are not part of the current implementation. The runnable
`examples/behavior_specification.py` demonstrates five document-review cases
without calling an LLM.
