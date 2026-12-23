"""
PromptEdge — Ollama AI Provider Adapter

Calls a local Ollama instance (http://localhost:11434) to generate a
response using a locally running model (default: llama3.2:1b).

Design (paper §5.1, §7):
- Same ProviderResponse shape as mock_adapter -> provider-agnostic gateway
- Reads OLLAMA_BASE_URL from settings
- Timeout configurable (small models can be slow on first call)
- Privacy: never logs the full prompt or response
"""

from __future__ import annotations

import httpx

from app.core.config import settings
from app.providers.base import ProviderResponse


# Default model if not provided in the request
DEFAULT_OLLAMA_MODEL = "llama3.2:1b"

# Small local models can take a few seconds on first call; be patient.
OLLAMA_TIMEOUT_SECONDS = 120.0


def call_ollama_provider(prompt: str, model: str | None = None) -> ProviderResponse:
    """
    Send `prompt` to the local Ollama server and return a ProviderResponse.

    Raises:
        httpx.HTTPError: if the Ollama server is unreachable.
        RuntimeError: if Ollama returns an error payload.
    """
    model_name = model or DEFAULT_OLLAMA_MODEL
    url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"

    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
    }

    try:
        response = httpx.post(url, json=payload, timeout=OLLAMA_TIMEOUT_SECONDS)
        response.raise_for_status()
    except httpx.HTTPError as e:
        raise RuntimeError(f"Ollama request failed: {e}") from e

    data = response.json()

    if "error" in data:
        raise RuntimeError(f"Ollama error: {data['error']}")

    content = data.get("response", "")
    return ProviderResponse(
        content=content,
        provider="ollama",
        model=model_name,
        finish_reason=data.get("done_reason", "stop"),
    )