"""Load instructions from document formats."""

from instructum.loaders.base import InstructionLoader
from instructum.loaders.markdown import MarkdownLoader
from instructum.loaders.pdf import PDFLoader
from instructum.loaders.registry import LoaderRegistry
from instructum.loaders.text import TextLoader

__all__ = ["InstructionLoader", "LoaderRegistry", "MarkdownLoader", "PDFLoader", "TextLoader"]
