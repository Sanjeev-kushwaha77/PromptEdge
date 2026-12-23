"""
PromptEdge — Redaction Service

Given a prompt and a list of Finding objects, return a copy of the
prompt with sensitive spans masked.

Used when the policy engine returns action="redact".

Design:
- Masks spans from Finding.start .. Finding.end (inclusive-exclusive)
- Works right-to-left so earlier offsets stay valid
- Replacement text: "<REDACTED:{rule_id}>"
"""

from __future__ import annotations

from typing import List

from app.security.prompt_inspection import Finding


def redact_findings(text: str, findings: List[Finding]) -> str:
    """
    Replace each finding's span with a placeholder.

    Returns a new string; the original is not modified.
    """
    if not findings:
        return text

    # Sort by start descending so replacements don't shift later offsets
    ordered = sorted(findings, key=lambda f: f.start, reverse=True)

    result = text
    for f in ordered:
        placeholder = f"<REDACTED:{f.rule_id}>"
        result = result[: f.start] + placeholder + result[f.end :]

    return result