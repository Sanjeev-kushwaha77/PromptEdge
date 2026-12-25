"""
PromptEdge — Reversible Tokenization (Step 21C)

Replaces PII findings with consistent tokens (e.g. {{EMAIL_1}}, {{NAME_1}})
that preserve semantic relationships for AI reasoning, and restores
original values in AI responses.

Design (paper — bounded reversible tokenization):
- Per-request mapping only (in-memory, never persisted)
- Consistent tokens for same value within a request
- Restores ONLY values that were tokenized (no false restore)
- Privacy: mapping is never sent to AI, never persisted to DB

Limitations (documented as future work):
- Text prompts only — no file/spreadsheet structural parsing
- Per-request mapping — not persistent across requests
- No role-based field authorization on restore
- Same-value token consistency is within-request only

Public API:
- tokenize_text(text, findings) -> (tokenized_text, mapping)
- restore_text(text, mapping) -> restored_text
- is_tokenized(text) -> bool  (checks whether text contains {{TOKEN}} markers)
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from app.security.prompt_inspection import Finding


# ---------------------------------------------------------------------------
# Token format
# ---------------------------------------------------------------------------
# {{PII_EMAIL_1}}, {{PII_PERSON_NAME_1}}, etc.
# Format: {{<rule_id>_<counter>}}
# Use {{...}} so tokens are visually distinct from natural text.

_TOKEN_PATTERN = re.compile(r"\{\{([A-Z0-9_]+)_(\d+)\}\}")


# ---------------------------------------------------------------------------
# Tokenization
# ---------------------------------------------------------------------------

def tokenize_text(
    text: str,
    findings: List[Finding],
) -> Tuple[str, Dict[str, str]]:
    """
    Replace sensitive spans with consistent tokens.

    Returns (tokenized_text, mapping) where mapping is:
        {"{{PII_EMAIL_1}}": "john@acme.com", ...}

    Args:
        text: original prompt text
        findings: Finding objects (from inspect_prompt + inspect_pii)

    Behavior:
    - Only PII findings are tokenized (secrets/injection → policy blocks,
      so this function should not be called for those cases)
    - Same (rule_id, value) pair gets the SAME token within this call
    - Different values get different tokens
    - Replacements are done right-to-left to preserve offsets
    """
    if not text or not findings:
        return text, {}

    # Filter to PII findings only — secrets/injection don't reach this function
    # (they trigger `block` earlier in the pipeline).
    pii_findings = [f for f in findings if f.type == "pii"]
    if not pii_findings:
        return text, {}

    # Sort right-to-left so replacements don't shift earlier offsets
    ordered = sorted(pii_findings, key=lambda f: f.start, reverse=True)

    mapping: Dict[str, str] = {}       # token -> original value
    value_to_token: Dict[str, str] = {}  # (rule_id + value) -> token (dedupe same value)
    rule_counters: Dict[str, int] = {}   # rule_id -> next counter

    result = text

    for f in ordered:
        original_value = text[f.start : f.end]
        if not original_value:
            continue

        # Dedupe: same rule_id + same original value -> reuse existing token
        dedupe_key = f"{f.rule_id}::{original_value}"
        if dedupe_key in value_to_token:
            token = value_to_token[dedupe_key]
        else:
            # New token for this (rule_id, value) pair
            rule_counters[f.rule_id] = rule_counters.get(f.rule_id, 0) + 1
            n = rule_counters[f.rule_id]
            token = f"{{{{{f.rule_id}_{n}}}}}"
            mapping[token] = original_value
            value_to_token[dedupe_key] = token

        # Replace the span (right-to-left preserves earlier offsets)
        result = result[: f.start] + token + result[f.end :]

    return result, mapping


# ---------------------------------------------------------------------------
# Restoration
# ---------------------------------------------------------------------------

def restore_text(text: str, mapping: Dict[str, str]) -> str:
    """
    Replace tokens in `text` with original values from `mapping`.

    Safe for unmapped tokens: if a token appears that isn't in the mapping,
    it's left as-is (defensive — never crash or silently drop).

    Args:
        text: AI response text
        mapping: {"{{PII_EMAIL_1}}": "john@acme.com", ...}

    Returns: text with tokens restored to original values
    """
    if not text or not mapping:
        return text

    def _replace(match: re.Match) -> str:
        token = match.group(0)
        return mapping.get(token, token)  # leave unknown token untouched

    return _TOKEN_PATTERN.sub(_replace, text)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def is_tokenized(text: str) -> bool:
    """Return True if text contains any {{TOKEN}} markers."""
    if not text:
        return False
    return bool(_TOKEN_PATTERN.search(text))