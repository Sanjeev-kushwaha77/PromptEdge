"""
PromptEdge — Mock AI Provider Adapter

A fake AI provider that returns deterministic canned responses.
Used for:
  - Testing the full gateway pipeline without an external API key
  - Reproducible tests (same input -> same output every run)

Paper §5.1: "A mock/local model adapter first, followed by one real
provider adapter if access and time permit."

Real providers (OpenAI, Ollama) will implement the same interface later.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MockProviderResponse:
    """Normalized response from any provider adapter."""

    content: str
    provider: str = "mock"
    model: str = "mock-echo-1"
    finish_reason: str = "stop"


def call_mock_provider(prompt: str) -> MockProviderResponse:
    """
    Return a deterministic mock response.

    The response echoes a short, safe summary of the prompt so tests can
    verify the gateway forwarded the right text. It never includes the
    original full prompt (privacy-friendly).
    """
    # Keep it deterministic and short — never echo raw prompt content
    # (privacy by default, paper §12).
    preview = prompt[:40] if len(prompt) > 40 else prompt
    content = f"[mock-ai] Received {len(prompt)} characters. Preview: {preview!r}"

    return MockProviderResponse(content=content)