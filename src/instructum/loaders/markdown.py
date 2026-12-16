"""Markdown instruction loader with optional TOML front matter."""

from pathlib import Path

from instructum.exceptions import InstructionLoadError, InvalidMetadataError
from instructum.instruction import Instruction
from instructum.loaders.base import InstructionLoader
from instructum.loaders.metadata import parse_toml, split_metadata


class MarkdownLoader(InstructionLoader):
    extensions = frozenset({".md", ".markdown"})

    def load(self, path: Path) -> Instruction:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise InstructionLoadError(f"Could not read Markdown instruction {path}: {exc}") from exc

        metadata: dict[str, object] = {}
        content = text
        lines = text.splitlines(keepends=True)
        if lines and lines[0].strip() == "+++":
            closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "+++"), None)
            if closing is None:
                raise InvalidMetadataError(f"Unterminated TOML front matter in {path}")
            front_matter = "".join(lines[1:closing])
            fields, metadata = split_metadata(parse_toml(front_matter, path), path)
            content = "".join(lines[closing + 1 :])
            try:
                return Instruction(
                    content=content,
                    id=fields.get("id"),
                    title=fields.get("title"),
                    version=fields.get("version"),
                    source=str(path),
                    metadata={"format": "markdown", **metadata},
                )
            except (TypeError, ValueError) as exc:
                raise InvalidMetadataError(f"Invalid metadata in {path}: {exc}") from exc

        return Instruction(content=content, title=path.stem, source=str(path), metadata={"format": "markdown"})
