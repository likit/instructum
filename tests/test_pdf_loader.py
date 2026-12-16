import builtins
import sys
import types

import pytest

from instructum import Instruction, InstructionLoadError, TextExtractionError


def install_fake_pypdf(monkeypatch, pages):
    class Page:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class Reader:
        def __init__(self, path):
            self.pages = [Page(text) for text in pages]

    monkeypatch.setitem(sys.modules, "pypdf", types.SimpleNamespace(PdfReader=Reader))


def test_pdf_extraction_order_and_empty_pages(tmp_path, monkeypatch):
    install_fake_pypdf(monkeypatch, ["first", None, "second"])
    path = tmp_path / "review.pdf"
    path.write_bytes(b"fake")
    instruction = Instruction.from_file(path)
    assert instruction.content == "first\n\nsecond"
    assert instruction.metadata["page_count"] == 3
    assert instruction.metadata["pages_without_text"] == [2]


def test_pdf_no_text_and_missing_dependency(tmp_path, monkeypatch):
    path = tmp_path / "empty.pdf"
    path.write_bytes(b"fake")
    install_fake_pypdf(monkeypatch, ["", None])
    with pytest.raises(TextExtractionError, match="No extractable text"):
        Instruction.from_file(path)

    monkeypatch.delitem(sys.modules, "pypdf")
    original_import = builtins.__import__

    def import_without_pypdf(name, *args, **kwargs):
        if name == "pypdf":
            raise ImportError("blocked for test")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_pypdf)
    with pytest.raises(InstructionLoadError, match=r"pip install instructum\[pdf\]"):
        Instruction.from_file(path)
