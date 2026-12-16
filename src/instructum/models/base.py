"""Structural interface for chat model adapters."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol, runtime_checkable


@runtime_checkable
class ModelAdapter(Protocol):
    """A provider-neutral adapter that returns a chat response."""

    model: str

    def chat(self, messages: Sequence[Mapping[str, str]]) -> str:
        """Send role-tagged messages and return assistant text."""
        ...
