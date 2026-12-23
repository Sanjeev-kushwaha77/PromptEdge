"""
PromptEdge — Provider Base Types

Shared response shape for all AI provider adapters (mock, ollama, later
OpenAI etc.). Keeping one response type makes the gateway provider-agnostic.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ProviderResponse:
    """Normalized response from any provider adapter."""

    content: str
    provider: str = "unknown"
    model: str = "unknown"
    finish_reason: str = "stop"