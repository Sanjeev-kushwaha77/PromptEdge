"""
PromptEdge — Prompt Inspection: Secret Detection Engine (Baseline)

Regex-only detection of secrets in AI prompts: API keys, tokens, passwords.
This is the BASELINE detector (paper §5). PII detection via Presidio lives
in dlp_engine.py and is a SEPARATE layer.

Privacy note (paper §12):
- Findings store a MASKED preview, never the full matched secret.
- Raw prompt text is never stored by this module.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    """A single detection result. Returned as a list from inspect_prompt()."""

    rule_id: str            # e.g. "SECRET_OPENAI_KEY"
    type: str               # "secret" (future: "pii", "prompt_injection")
    matched_preview: str    # MASKED — never the full secret
    start: int              # character offset in original text
    end: int                # character offset (exclusive)
    severity: str = "high"  # "high" / "medium" / "low"


# ---------------------------------------------------------------------------
# Detection rules (rule_id, regex, severity)
# ---------------------------------------------------------------------------

# OpenAI-style secret key: sk- followed by 20+ alphanumerics
_RULE_OPENAI_KEY = (
    "SECRET_OPENAI_KEY",
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    "high",
)

# GitHub personal access token (classic): ghp_ + 36 alphanumerics
_RULE_GITHUB_TOKEN = (
    "SECRET_GITHUB_TOKEN",
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    "high",
)

# AWS access key ID: AKIA + 16 uppercase alphanumerics
_RULE_AWS_ACCESS_KEY = (
    "SECRET_AWS_ACCESS_KEY",
    re.compile(r"AKIA[0-9A-Z]{16}"),
    "high",
)

# Password assignment: password=value or password: value
_RULE_PASSWORD_ASSIGN = (
    "SECRET_PASSWORD_ASSIGN",
    re.compile(r"(?i)\bpassword\s*[:=]\s*\S+"),
    "high",
)

# Bearer token: "Bearer <token>"
_RULE_BEARER_TOKEN = (
    "SECRET_BEARER_TOKEN",
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"),
    "high",
)

_ALL_RULES = [
    _RULE_OPENAI_KEY,
    _RULE_GITHUB_TOKEN,
    _RULE_AWS_ACCESS_KEY,
    _RULE_PASSWORD_ASSIGN,
    _RULE_BEARER_TOKEN,
]


# ---------------------------------------------------------------------------
# Masking helper
# ---------------------------------------------------------------------------

def _mask_preview(text: str) -> str:
    """
    Return a safe preview of a matched secret.

    Keeps the first 4 chars and last 2 chars, replaces the middle with '***'.
    For short matches (<8 chars), returns all '***' to avoid leaking content.
    """
    n = len(text)
    if n < 8:
        return "*" * n
    return f"{text[:4]}***{text[-2:]}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def inspect_prompt(text: str) -> List[Finding]:
    """
    Run all secret-detection regex rules against `text`.

    Returns a list of Finding objects. Empty list = no secrets detected.
    Overlapping matches are NOT merged yet — a later step adds that.
    """
    if not text:
        return []

    findings: List[Finding] = []

    for rule_id, pattern, severity in _ALL_RULES:
        for match in pattern.finditer(text):
            findings.append(
                Finding(
                    rule_id=rule_id,
                    type="secret",
                    matched_preview=_mask_preview(match.group(0)),
                    start=match.start(),
                    end=match.end(),
                    severity=severity,
                )
            )

    return findings