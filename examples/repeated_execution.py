"""Run an instruction repeatedly and explicitly export the results as JSON."""

import json
from pathlib import Path

from instructum import Executor, Instruction, OllamaAdapter


instruction = Instruction.from_file("examples/instructions/summarize.md")
executor = Executor(OllamaAdapter(model="llama3.2"))
results = [
    executor.run(instruction, "Paste the text to summarize here.")
    for _ in range(5)
]

for result in results:
    print(f"Execution ID: {result.execution_id}")
    print(f"Model: {result.model}")
    print(f"Instruction hash: {result.instruction_hash}")
    print(f"Duration: {result.duration_ms:.2f} ms")
    print(f"Output: {result.output}\n")

# Results are not written automatically; export only when explicitly requested.
Path("execution-results.json").write_text(
    json.dumps([result.to_dict() for result in results], ensure_ascii=False, indent=2),
    encoding="utf-8",
)
