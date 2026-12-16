"""Tools for managing, validating, and executing instructions."""

__version__ = "0.1.0"

from instructum.models import OllamaAdapter, OllamaError

__all__ = ["OllamaAdapter", "OllamaError", "__version__"]
