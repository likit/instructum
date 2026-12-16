"""Stateless execution of instructions through structural model adapters."""

from __future__ import annotations

import hashlib
import time
from datetime import datetime, timezone
from uuid import uuid4

from instructum.exceptions import ExecutionError
from instructum.execution.result import ExecutionResult
from instructum.instruction import Instruction
from instructum.models.base import ModelAdapter


class Executor:
    """Execute instructions using a provider-neutral chat adapter."""

    def __init__(self, model: ModelAdapter) -> None:
        if not isinstance(getattr(model, "model", None), str) or not model.model.strip():
            raise TypeError("model adapter must expose a non-empty string 'model'")
        if not callable(getattr(model, "chat", None)):
            raise TypeError("model adapter must provide a callable chat(messages) method")
        self.model = model

    def build_messages(self, instruction_content: str, input: str) -> list[dict[str, str]]:
        """Build the default independent system and user messages."""
        return [
            {"role": "system", "content": instruction_content},
            {"role": "user", "content": input},
        ]

    def run(self, instruction: Instruction, input: str) -> ExecutionResult:
        if not isinstance(instruction, Instruction):
            raise TypeError("instruction must be an Instruction instance")
        content = instruction.content
        if not isinstance(content, str) or not content.strip():
            raise ValueError("instruction content must be a non-empty string")
        if not isinstance(input, str):
            raise TypeError("input must be a string")

        # Capture all mutable or caller-owned values before invoking the adapter.
        instruction_content = content
        instruction_id = instruction.id
        instruction_version = instruction.version
        user_input = input
        instruction_hash = hashlib.sha256(instruction_content.encode("utf-8")).hexdigest()
        execution_id = str(uuid4())
        started_at = datetime.now(timezone.utc)
        started_clock = time.perf_counter()
        try:
            response = self.model.chat(self.build_messages(instruction_content, user_input))
        except Exception as exc:
            raise ExecutionError(
                f"Execution {execution_id} failed for model {self.model.model!r}: model adapter error"
            ) from exc
        completed_at = datetime.now(timezone.utc)
        duration_ms = max(0.0, (time.perf_counter() - started_clock) * 1000)
        if not isinstance(response, str) or not response.strip():
            raise ExecutionError(
                f"Execution {execution_id} failed for model {self.model.model!r}: invalid empty model response"
            )

        return ExecutionResult(
            execution_id=execution_id,
            instruction_id=instruction_id,
            instruction_version=instruction_version,
            instruction_hash=instruction_hash,
            model=self.model.model,
            adapter=type(self.model).__name__,
            input=user_input,
            output=response,
            started_at=started_at,
            completed_at=completed_at,
            duration_ms=duration_ms,
        )
