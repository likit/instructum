"""Format-independent instruction representation and file loading API."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from instructum.exceptions import InstructionLoadError, InvalidMetadataError, UnsupportedFormatError


@dataclass
class Instruction:
    """A single human- or machine-readable instruction."""

    content: str
    id: str | None = None
    title: str | None = None
    version: str | None = None
    source: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("instruction content must be a non-empty string")
        if not isinstance(self.metadata, dict):
            raise TypeError("metadata must be a dictionary")

    def __str__(self) -> str:
        return self.title or self.id or self.content

    @classmethod
    def from_file(cls, path: str | Path, *, registry: Any = None, **overrides: Any) -> "Instruction":
        """Load one instruction and optionally override its metadata fields.

        A sibling TOML file with the same stem is automatically applied between
        loader-provided values and explicit keyword overrides.
        """
        source_path = Path(path)
        from instructum.loaders.registry import LoaderRegistry

        registry = registry or LoaderRegistry()
        # Resolve the extension before checking existence so unsupported formats
        # are reported consistently for both present and missing paths.
        loader = registry.resolve(source_path)
        if not source_path.is_file():
            raise InstructionLoadError(f"Instruction file does not exist: {source_path}")
        from instructum.loaders.metadata import PROTECTED_METADATA, read_sidecar, split_metadata

        embedded = loader.load(source_path)
        try:
            sidecar_fields, sidecar_metadata = split_metadata(read_sidecar(source_path), source_path.with_suffix(".toml"))
        except InvalidMetadataError:
            raise
        allowed = {"id", "title", "version"}
        unknown = set(overrides) - allowed - {"metadata"}
        if unknown:
            raise TypeError(f"Unexpected instruction override(s): {', '.join(sorted(unknown))}")
        explicit_metadata = overrides.pop("metadata", {})
        if not isinstance(explicit_metadata, dict):
            raise InvalidMetadataError("Explicit metadata must be a dictionary")
        if PROTECTED_METADATA.intersection(explicit_metadata):
            key = sorted(PROTECTED_METADATA.intersection(explicit_metadata))[0]
            raise InvalidMetadataError(f"Metadata key {key!r} is reserved")

        field_values: dict[str, Any] = {
            "id": embedded.id,
            "title": embedded.title,
            "version": embedded.version,
        }
        field_values.update(sidecar_fields)
        field_values.update(overrides)
        extras = {**embedded.metadata, **sidecar_metadata, **explicit_metadata}
        # The source and extraction provenance are always controlled by the loader.
        extras.update({k: v for k, v in embedded.metadata.items() if k in PROTECTED_METADATA})
        return cls(
            content=embedded.content,
            id=field_values["id"],
            title=field_values["title"],
            version=field_values["version"],
            source=embedded.source,
            metadata=extras,
        )

    def __repr__(self) -> str:
        return (
            f"Instruction(id={self.id!r}, title={self.title!r}, version={self.version!r}, "
            f"source={self.source!r}, content={self.content!r}, metadata={self.metadata!r})"
        )
