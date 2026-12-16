"""A small adapter for Ollama's local chat API."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OllamaError(RuntimeError):
    """Raised when Ollama cannot complete a chat request."""


class OllamaAdapter:
    """Send chat messages to an Ollama server.

    Args:
        model: A model already available to the Ollama server, such as
            ``"llama3.2"``.
        host: Ollama server base URL. Defaults to the local server.
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        model: str,
        host: str = "http://localhost:11434",
        timeout: float = 120.0,
    ) -> None:
        if not model.strip():
            raise ValueError("model must not be empty")
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout

    def chat(self, messages: Sequence[Mapping[str, str]]) -> str:
        """Return the assistant response for a sequence of chat messages."""
        if not messages:
            raise ValueError("messages must contain at least one message")

        payload = json.dumps(
            {
                "model": self.model,
                "messages": list(messages),
                "stream": False,
            }
        ).encode("utf-8")
        request = Request(
            f"{self.host}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise OllamaError(f"Ollama returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError) as exc:
            raise OllamaError(
                f"Could not reach Ollama at {self.host}. Is the server running?"
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OllamaError("Ollama returned an invalid JSON response") from exc

        try:
            return result["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise OllamaError("Ollama response did not contain message content") from exc
