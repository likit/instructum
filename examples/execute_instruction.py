"""Load and execute a Markdown instruction with a local Ollama model."""

from instructum import Executor, Instruction, OllamaAdapter


instruction = Instruction.from_file("examples/instructions/summarize.md")
executor = Executor(OllamaAdapter(model="llama3.2"))
result = executor.run(instruction, "Paste the text to summarize here.")

print(result.output)
print(f"Execution: {result.execution_id}")
print(f"Model: {result.model}")
print(f"Instruction hash: {result.instruction_hash}")
print(f"Duration: {result.duration_ms:.2f} ms")
