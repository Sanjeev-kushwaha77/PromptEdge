"""
PromptEdge — Mock AI Provider Adapter

A fake AI provider that returns deterministic canned responses.
Used for testing the full gateway pipeline without an external API key.

Paper §5.1: "A mock/local model adapter first, followed by one real
provider adapter if access and time permit."
"""

from __future__ import annotations

from app.providers.base import ProviderResponse


def call_mock_provider(prompt: str) -> ProviderResponse:
    """
    Return a deterministic mock response.

    Echoes a short, safe preview so tests can verify the gateway
    forwarded the right text. Never echoes the full prompt (privacy).
    """
    preview = prompt[:40] if len(prompt) > 40 else prompt
    content = f"[mock-ai] Received {len(prompt)} characters. Preview: {preview!r}"

    return ProviderResponse(
        content=content,
        provider="mock",
        model="mock-echo-1",
        finish_reason="stop",
    )