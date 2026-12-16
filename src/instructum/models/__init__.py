"""Model-provider adapters."""

from instructum.models.ollama import OllamaAdapter, OllamaError
from instructum.models.base import ModelAdapter

__all__ = ["ModelAdapter", "OllamaAdapter", "OllamaError"]
