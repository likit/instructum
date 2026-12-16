"""PDF instruction loader; pypdf is imported only when this loader is used."""

from pathlib import Path

from instructum.exceptions import InstructionLoadError, TextExtractionError
from instructum.instruction import Instruction
from instructum.loaders.base import InstructionLoader


class PDFLoader(InstructionLoader):
    extensions = frozenset({".pdf"})

    def load(self, path: Path) -> Instruction:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise InstructionLoadError(
                "PDF support requires pypdf; install it with 'pip install instructum[pdf]'"
            ) from exc

        try:
            reader = PdfReader(str(path))
            page_texts: list[str] = []
            pages_without_text: list[int] = []
            for number, page in enumerate(reader.pages, start=1):
                text = page.extract_text()
                if text is None or not text.strip():
                    pages_without_text.append(number)
                else:
                    page_texts.append(text)
            content = "\n\n".join(page_texts)
        except Exception as exc:
            raise TextExtractionError(f"Could not extract text from PDF {path}: {exc}") from exc

        if not content.strip():
            raise TextExtractionError(f"No extractable text found in PDF {path}")
        return Instruction(
            content=content,
            title=path.stem,
            source=str(path),
            metadata={
                "format": "pdf",
                "page_count": len(reader.pages),
                "pages_without_text": pages_without_text,
            },
        )
