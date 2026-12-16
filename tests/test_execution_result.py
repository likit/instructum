from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from instructum import ExecutionResult, Executor, Instruction


class Adapter:
    model = "serial-model"

    def chat(self, messages):
        return "ผลลัพธ์"


def test_result_round_trip_dict_and_json_with_unicode():
    result = Executor(Adapter()).run(Instruction(content="คำสั่ง"), "ข้อมูล")
    as_dict = result.to_dict()
    restored = ExecutionResult.from_dict(as_dict)
    json_value = result.to_json()
    from_json = ExecutionResult.from_json(json_value)
    assert restored == result
    assert from_json == result
    assert "ผลลัพธ์" in json_value
    assert from_json.started_at.tzinfo is not None
    with pytest.raises(FrozenInstanceError):
        result.model = "changed"


def test_execution_ids_are_unique_and_hashes_track_exact_content():
    executor = Executor(Adapter())
    first = executor.run(Instruction(content="same"), "x")
    second = executor.run(Instruction(content="same"), "x")
    changed = executor.run(Instruction(content="same "), "x")
    assert first.execution_id != second.execution_id
    assert first.instruction_hash == second.instruction_hash
    assert first.instruction_hash != changed.instruction_hash
