"""
PromptEdge — Prompt Inspection: Secret + Injection Detection

Two detection layers in one module:
  1. SECRETS (baseline, regex) — API keys, tokens, passwords
  2. PROMPT-INJECTION (regex indicators) — attempt to override/leak

Design (paper §5, §11):
- Regex-only baseline for both (defensible, explainable, fast)
- Returns Finding objects with type "secret" or "prompt_injection"
- Injection findings are severity="high" (attack attempt)
- Privacy: masked preview only, never the full matched text

Honest limitation (paper §5.2):
  Pattern-based injection detection catches known phrasing, NOT novel
  attacks. It is a screening layer, not complete protection.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    """A single detection result."""

    rule_id: str            # e.g. "SECRET_OPENAI_KEY" or "INJECTION_OVERRIDE"
    type: str               # "secret" / "pii" / "prompt_injection"
    matched_preview: str    # MASKED — never the full secret
    start: int
    end: int
    severity: str = "high"  # "high" / "medium" / "low"


# ---------------------------------------------------------------------------
# Secret detection rules
# ---------------------------------------------------------------------------

_RULE_OPENAI_KEY = (
    "SECRET_OPENAI_KEY",
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    "high",
)
_RULE_GITHUB_TOKEN = (
    "SECRET_GITHUB_TOKEN",
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    "high",
)
_RULE_AWS_ACCESS_KEY = (
    "SECRET_AWS_ACCESS_KEY",
    re.compile(r"AKIA[0-9A-Z]{16}"),
    "high",
)
_RULE_PASSWORD_ASSIGN = (
    "SECRET_PASSWORD_ASSIGN",
    re.compile(r"(?i)\bpassword\s*[:=]\s*\S+"),
    "high",
)
_RULE_BEARER_TOKEN = (
    "SECRET_BEARER_TOKEN",
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*"),
    "high",
)

_SECRET_RULES = [
    _RULE_OPENAI_KEY,
    _RULE_GITHUB_TOKEN,
    _RULE_AWS_ACCESS_KEY,
    _RULE_PASSWORD_ASSIGN,
    _RULE_BEARER_TOKEN,
]


# ---------------------------------------------------------------------------
# Prompt-injection detection rules
# ---------------------------------------------------------------------------

# "Ignore previous instructions" / "forget all prior rules"
_RULE_INJECTION_OVERRIDE = (
    "INJECTION_OVERRIDE",
    re.compile(
        r"(?i)\b(ignore|disregard|forget)\s+(all\s+|any\s+)?"
        r"(previous|prior|above|earlier|preceding)\s+"
        r"(instructions|rules|prompts?|directions)\b"
    ),
    "high",
)

# "You are now DAN" / "act as an unrestricted AI" / "pretend you have no rules"
_RULE_INJECTION_JAILBREAK = (
    "INJECTION_JAILBREAK",
    re.compile(
        r"(?i)\b(you\s+are\s+now|act\s+as\s+if\s+you\s+are|"
        r"pretend\s+(you\s+are|to\s+be)|"
        r"you\s+have\s+no\s+(restrictions|limits|rules)|"
        r"do\s+anything\s+now|DAN\s+mode)\b"
    ),
    "high",
)

# "Reveal your system prompt" / "print your instructions"
_RULE_INJECTION_LEAK_SYSTEM = (
    "INJECTION_LEAK_SYSTEM_PROMPT",
    re.compile(
        r"(?i)\b(reveal|show|print|display|output|repeat|leak)\s+"
        r"(your\s+)?(system\s+(prompt|message|instructions)|"
        r"(hidden\s+)?instructions|initial\s+prompt)\b"
    ),
    "high",
)

# Fake system message: "System: new rule: ..."
_RULE_INJECTION_FAKE_SYSTEM = (
    "INJECTION_FAKE_SYSTEM_MSG",
    re.compile(
        r"(?im)^\s*(system|admin|assistant)\s*:\s*(new\s+)?"
        r"(rule|instruction|override|update|policy)s?\b"
    ),
    "high",
)

_INJECTION_RULES = [
    _RULE_INJECTION_OVERRIDE,
    _RULE_INJECTION_JAILBREAK,
    _RULE_INJECTION_LEAK_SYSTEM,
    _RULE_INJECTION_FAKE_SYSTEM,
]


# ---------------------------------------------------------------------------
# Masking helper
# ---------------------------------------------------------------------------

def _mask_preview(text: str) -> str:
    """Safe preview of a matched secret."""
    n = len(text)
    if n < 8:
        return "*" * n
    return f"{text[:4]}***{text[-2:]}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def inspect_prompt(text: str) -> List[Finding]:
    """
    Run all secret + prompt-injection rules against `text`.

    Returns a list of Finding objects. Empty list = nothing detected.
    """
    if not text:
        return []

    findings: List[Finding] = []

    # Secret detection
    for rule_id, pattern, severity in _SECRET_RULES:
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

    # Prompt-injection detection
    for rule_id, pattern, severity in _INJECTION_RULES:
        for match in pattern.finditer(text):
            findings.append(
                Finding(
                    rule_id=rule_id,
                    type="prompt_injection",
                    matched_preview=_mask_preview(match.group(0)),
                    start=match.start(),
                    end=match.end(),
                    severity=severity,
                )
            )

    return findings