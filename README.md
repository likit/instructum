# instructum

A Python framework for managing, validating, and executing instructions for humans and AI agents.

## Development setup

Create and activate a virtual environment, then install the package in editable mode:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

The package source lives in `src/instructum/`.

## Try with Ollama

Install and start [Ollama](https://ollama.com), then pull a model (for example,
`ollama pull llama3.2`). With the Ollama server running, use the adapter:

```python
from instructum import OllamaAdapter

model = OllamaAdapter(model="llama3.2")
answer = model.chat([
    {"role": "user", "content": "Explain what a Python virtual environment is."}
])
print(answer)
```

The adapter uses Ollama's local `/api/chat` endpoint and Python's standard
library, so it adds no runtime package dependencies. You can pass a different
server URL with `host`, for example `OllamaAdapter("llama3.2", host="http://127.0.0.1:11434")`.
