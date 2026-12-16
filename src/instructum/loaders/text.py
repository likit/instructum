"""Plain text instruction loader."""

from pathlib import Path

from instructum.exceptions import InstructionLoadError
from instructum.instruction import Instruction
from instructum.loaders.base import InstructionLoader


class TextLoader(InstructionLoader):
    extensions = frozenset({".txt"})

    def load(self, path: Path) -> Instruction:
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise InstructionLoadError(f"Could not read text instruction {path}: {exc}") from exc
        return Instruction(
            content=content,
            title=path.stem,
            source=str(path),
            metadata={"format": "text"},
        )
