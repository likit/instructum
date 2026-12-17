"""Exceptions raised while working with instructions."""


class InstructionError(Exception):
    """Base exception for instruction-related errors."""


class InstructionLoadError(InstructionError):
    """Raised when an instruction cannot be loaded from a source."""


class UnsupportedFormatError(InstructionLoadError):
    """Raised when no loader supports a source file's extension."""


class InvalidMetadataError(InstructionLoadError):
    """Raised when embedded or sidecar metadata is invalid."""


class TextExtractionError(InstructionLoadError):
    """Raised when text cannot be extracted from a document."""


class ExecutionError(InstructionError):
    """Raised when an instruction cannot be executed successfully."""


class BehaviorSpecificationError(InstructionError):
    """Raised when a behavioral specification is invalid."""


class ScenarioError(BehaviorSpecificationError):
    """Raised when a scenario is invalid."""


class ExpectationError(BehaviorSpecificationError):
    """Raised when an expectation is invalid."""


class FixtureError(BehaviorSpecificationError):
    """Raised when fixture data is invalid or cannot be read."""


class EvaluationError(InstructionError):
    """Raised when an evaluation cannot be completed as configured."""


class EvaluatorConfigurationError(EvaluationError):
    """Raised when an evaluator's parameters are invalid."""


class ScenarioRunError(InstructionError):
    """Raised when a behavioral experiment cannot be configured or run."""
