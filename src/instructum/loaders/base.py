"""Base class for instruction document loaders."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from instructum.instruction import Instruction


class InstructionLoader(ABC):
    """Extract one instruction from a supported document format."""

    extensions: frozenset[str] = frozenset()

    @abstractmethod
    def load(self, path: Path) -> Instruction:
        """Load an instruction from ``path``."""
