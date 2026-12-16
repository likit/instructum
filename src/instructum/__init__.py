"""Tools for managing, validating, and executing instructions."""

__version__ = "0.1.0"

from instructum.exceptions import (
    InstructionError,
    InstructionLoadError,
    ExecutionError,
    InvalidMetadataError,
    TextExtractionError,
    UnsupportedFormatError,
)
from instructum.instruction import Instruction
from instructum.execution import ExecutionResult, Executor
from instructum.evaluation import EvaluationResult, EvaluationStatus, Evaluator, EvaluatorRegistry
from instructum.exceptions import EvaluationError, EvaluatorConfigurationError
from instructum.loaders import InstructionLoader, LoaderRegistry, MarkdownLoader, PDFLoader, TextLoader
from instructum.models import ModelAdapter, OllamaAdapter, OllamaError

__all__ = [
    "Instruction",
    "InstructionError",
    "ExecutionError",
    "ExecutionResult",
    "Executor",
    "EvaluationError",
    "EvaluatorConfigurationError",
    "EvaluationResult",
    "EvaluationStatus",
    "Evaluator",
    "EvaluatorRegistry",
    "InstructionLoadError",
    "InstructionLoader",
    "InvalidMetadataError",
    "LoaderRegistry",
    "MarkdownLoader",
    "ModelAdapter",
    "OllamaAdapter",
    "OllamaError",
    "PDFLoader",
    "TextExtractionError",
    "TextLoader",
    "UnsupportedFormatError",
    "__version__",
]
