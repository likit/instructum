import hashlib
from datetime import timezone

import pytest

from instructum import ExecutionError, Executor, Instruction, ModelAdapter


class FakeAdapter:
    model = "fake-model"

    def __init__(self, response="ตอบแล้ว"):
        self.response = response
        self.calls = []

    def chat(self, messages):
        self.calls.append(messages)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def test_executor_preserves_messages_and_tracks_result():
    adapter = FakeAdapter()
    assert isinstance(adapter, ModelAdapter)
    instruction = Instruction(id="INS-1", version="1.0", content="  Follow exactly.  ")
    task = "สวัสดีครับ"
    result = Executor(adapter).run(instruction, task)
    assert adapter.calls == [[
        {"role": "system", "content": "  Follow exactly.  "},
        {"role": "user", "content": task},
    ]]
    assert result.instruction_hash == hashlib.sha256(b"  Follow exactly.  ").hexdigest()
    assert result.instruction_id == "INS-1"
    assert result.instruction_version == "1.0"
    assert result.model == "fake-model"
    assert result.adapter == "FakeAdapter"
    assert result.output == "ตอบแล้ว"
    assert result.started_at.tzinfo == timezone.utc
    assert result.completed_at.tzinfo == timezone.utc
    assert result.duration_ms >= 0
    assert "สวัสดีครับ" not in repr(result)
    assert "ตอบแล้ว" not in repr(result)


def test_empty_input_and_repeated_calls_are_independent():
    adapter = FakeAdapter("ok")
    executor = Executor(adapter)
    instruction = Instruction(content="Self-contained task")
    first = executor.run(instruction, "")
    instruction.content = "Changed later"
    second = executor.run(instruction, "next")
    assert first.execution_id != second.execution_id
    assert first.instruction_hash == hashlib.sha256(b"Self-contained task").hexdigest()
    assert adapter.calls[0] == [
        {"role": "system", "content": "Self-contained task"},
        {"role": "user", "content": ""},
    ]
    assert len(adapter.calls[1]) == 2


@pytest.mark.parametrize("bad_input", [None, 1, [], object()])
def test_rejects_non_string_input(bad_input):
    with pytest.raises(TypeError, match="input must be a string"):
        Executor(FakeAdapter()).run(Instruction(content="Do"), bad_input)


def test_rejects_invalid_instruction_and_response():
    executor = Executor(FakeAdapter(" \n"))
    with pytest.raises(TypeError, match="Instruction"):
        executor.run("not an instruction", "input")
    with pytest.raises(ExecutionError, match="invalid empty model response"):
        executor.run(Instruction(content="Do"), "input")


def test_wraps_adapter_failures_without_content():
    original = RuntimeError("provider broke")
    instruction = Instruction(content="SECRET INSTRUCTION")
    with pytest.raises(ExecutionError) as error:
        Executor(FakeAdapter(original)).run(instruction, "SECRET INPUT")
    assert error.value.__cause__ is original
    assert "SECRET" not in str(error.value)
    assert "fake-model" in str(error.value)


def test_loaded_instruction_executes(tmp_path):
    path = tmp_path / "task.txt"
    path.write_text("Summarize faithfully.", encoding="utf-8")
    result = Executor(FakeAdapter("summary")).run(Instruction.from_file(path), "English and ภาษาไทย")
    assert result.output == "summary"
    assert result.instruction_hash == hashlib.sha256(b"Summarize faithfully.").hexdigest()
