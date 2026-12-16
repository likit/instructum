"""Extension-based registry for instruction loaders."""

from pathlib import Path

from instructum.exceptions import UnsupportedFormatError
from instructum.instruction import Instruction
from instructum.loaders.base import InstructionLoader
from instructum.loaders.markdown import MarkdownLoader
from instructum.loaders.pdf import PDFLoader
from instructum.loaders.text import TextLoader


class LoaderRegistry:
    """Resolve document paths to registered loaders."""

    def __init__(self, *, with_defaults: bool = True) -> None:
        self._loaders: dict[str, InstructionLoader] = {}
        if with_defaults:
            for loader in (TextLoader(), MarkdownLoader(), PDFLoader()):
                self.register_loader(loader)

    def register(self, extension: str, loader: InstructionLoader) -> None:
        """Register ``loader`` for one extension, such as ``.custom``."""
        normalized = extension.lower()
        if not normalized.startswith(".") or normalized == ".":
            raise ValueError("extension must start with a dot, e.g. '.custom'")
        self._loaders[normalized] = loader

    def register_loader(self, loader: InstructionLoader) -> None:
        """Register a loader for each extension it declares."""
        if not loader.extensions:
            raise ValueError("loader must declare at least one supported extension")
        for extension in loader.extensions:
            self.register(extension, loader)

    def load(self, path: Path) -> Instruction:
        return self.resolve(path).load(path)

    def resolve(self, path: Path) -> InstructionLoader:
        extension = path.suffix.lower()
        try:
            return self._loaders[extension]
        except KeyError as exc:
            raise UnsupportedFormatError(
                f"Unsupported instruction format {extension or '(no extension)'!r} for {path}"
            ) from exc
