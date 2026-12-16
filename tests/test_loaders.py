from pathlib import Path

import pytest

from instructum import (
    Instruction,
    InstructionError,
    InstructionLoader,
    LoaderRegistry,
    MarkdownLoader,
    TextLoader,
    UnsupportedFormatError,
)


def test_text_utf8_and_string_path(tmp_path):
    path = tmp_path / "review.txt"
    path.write_text("Review document.\nภาษาไทย", encoding="utf-8")
    instruction = Instruction.from_file(str(path))
    assert instruction.content == "Review document.\nภาษาไทย"
    assert instruction.title == "review"
    assert instruction.metadata["format"] == "text"


def test_markdown_front_matter_and_plain_markdown(tmp_path):
    path = tmp_path / "review.MD"
    path.write_text('+++\nid = "SOP-001"\ntitle = "Review"\nversion = "1.0"\ntags = ["quality"]\n+++\n\n# Steps\n\nDo it.', encoding="utf-8")
    instruction = Instruction.from_file(path)
    assert instruction.id == "SOP-001"
    assert instruction.content == "\n# Steps\n\nDo it."
    assert instruction.metadata["tags"] == ["quality"]
    plain = tmp_path / "plain.markdown"
    plain.write_text("# Plain\n\nKeep **formatting**.", encoding="utf-8")
    assert Instruction.from_file(plain).content == "# Plain\n\nKeep **formatting**."


def test_front_matter_errors_and_file_errors(tmp_path):
    path = tmp_path / "bad.md"
    path.write_text("+++\ntitle = [\n+++\nText", encoding="utf-8")
    with pytest.raises(InstructionError, match="TOML"):
        Instruction.from_file(path)
    with pytest.raises(InstructionError, match="does not exist"):
        Instruction.from_file(tmp_path / "missing.txt")
    with pytest.raises(UnsupportedFormatError, match="Unsupported"):
        Instruction.from_file(tmp_path / "unsupported.docx")


def test_custom_loader_registration(tmp_path):
    class CustomLoader(InstructionLoader):
        extensions = frozenset({".custom"})

        def load(self, path: Path) -> Instruction:
            return Instruction(content=path.read_text(), title="custom", source=str(path))

    path = tmp_path / "file.CUSTOM"
    path.write_text("custom content")
    registry = LoaderRegistry(with_defaults=False)
    registry.register(".custom", CustomLoader())
    assert registry.load(path).content == "custom content"
    assert Instruction.from_file(path, registry=registry).content == "custom content"


def test_ollama_api_remains_importable():
    from instructum import OllamaAdapter

    assert OllamaAdapter("example").model == "example"
