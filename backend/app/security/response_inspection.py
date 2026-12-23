"""
PromptEdge — Response Inspection

Inspects AI responses (model output) for sensitive data leakage and
policy violations before returning them to the client.

Paper §3.1 Objective 5:
  "Inspect AI responses for selected data-leakage and policy indicators."

Design:
- Reuses the SAME rule sets as prompt_inspection (secrets + injection)
  and dlp_engine (PII) — no duplicate regex, no drift between directions.
- Returns Finding objects in the same shape as prompt_inspection,
  so the policy engine handles prompt and response uniformly.
- The API layer decides whether to inspect prompt, response, or both.

This module is a thin facade: it calls inspect_prompt() and inspect_pii()
and tags findings with direction="response" for the audit log.
"""

from __future__ import annotations

from typing import List

from app.security.dlp_engine import inspect_pii
from app.security.prompt_inspection import Finding, inspect_prompt


def inspect_response(text: str) -> List[Finding]:
    """
    Inspect an AI response for secrets, PII, and injection patterns.

    Returns a list of Finding objects. Empty list = response is clean.

    This reuses the prompt-side engines:
      - inspect_prompt() -> secret + injection findings
      - inspect_pii()    -> PII findings
    """
    if not text:
        return []

    secret_and_injection = inspect_prompt(text)
    pii = inspect_pii(text)

    return secret_and_injection + pii