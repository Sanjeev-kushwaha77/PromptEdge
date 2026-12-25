"""
Tests: reversible tokenization (Step 21C).

Verifies:
- tokenize_text replaces PII spans with consistent tokens
- same value -> same token (dedupe)
- different values -> different tokens
- restore_text restores original values
- unknown tokens left untouched (safe)
- is_tokenized helper works
- round-trip: tokenize -> restore -> original text
"""

from __future__ import annotations

from app.security.prompt_inspection import Finding
from app.security.tokenization import (
    is_tokenized,
    restore_text,
    tokenize_text,
)


def _finding_for(text: str, rule_id: str, substring: str) -> Finding:
    """Build a Finding at the exact position of `substring` in `text`."""
    start = text.index(substring)
    end = start + len(substring)
    return Finding(
        rule_id=rule_id,
        type="pii",
        matched_preview="***",
        start=start,
        end=end,
        severity="medium",
    )


# ---------------------------------------------------------------------------
# Tokenize
# ---------------------------------------------------------------------------

def test_tokenize_single_pii():
    """One email -> one token, mapping returned."""
    text = "Email me at john@acme.com"
    f = _finding_for(text, "PII_EMAIL", "john@acme.com")

    tokenized, mapping = tokenize_text(text, [f])
    assert tokenized == "Email me at {{PII_EMAIL_1}}"
    assert mapping == {"{{PII_EMAIL_1}}": "john@acme.com"}


def test_tokenize_two_pii_different_types():
    """Name + email -> two tokens (different rule_ids)."""
    text = "My name is John Smith and email is john@acme.com"
    f1 = _finding_for(text, "PII_PERSON_NAME", "John Smith")
    f2 = _finding_for(text, "PII_EMAIL", "john@acme.com")

    tokenized, mapping = tokenize_text(text, [f1, f2])
    assert "{{PII_PERSON_NAME_1}}" in tokenized
    assert "{{PII_EMAIL_1}}" in tokenized
    assert mapping["{{PII_PERSON_NAME_1}}"] == "John Smith"
    assert mapping["{{PII_EMAIL_1}}"] == "john@acme.com"


def test_tokenize_same_value_twice_same_token():
    """Same email twice -> same token (dedupe)."""
    text = "Send to john@acme.com and confirm with john@acme.com"
    # Find both occurrences of the same email
    first_start = text.index("john@acme.com")
    second_start = text.index("john@acme.com", first_start + 1)
    f1 = Finding(rule_id="PII_EMAIL", type="pii", matched_preview="***",
                 start=first_start, end=first_start + len("john@acme.com"),
                 severity="medium")
    f2 = Finding(rule_id="PII_EMAIL", type="pii", matched_preview="***",
                 start=second_start, end=second_start + len("john@acme.com"),
                 severity="medium")

    tokenized, mapping = tokenize_text(text, [f1, f2])
    assert tokenized.count("{{PII_EMAIL_1}}") == 2
    assert "{{PII_EMAIL_2}}" not in tokenized
    assert len(mapping) == 1


def test_tokenize_different_values_different_tokens():
    """Two different emails -> two different tokens."""
    text = "Send to a@x.com and b@y.com"
    f1 = _finding_for(text, "PII_EMAIL", "a@x.com")
    f2 = _finding_for(text, "PII_EMAIL", "b@y.com")

    tokenized, mapping = tokenize_text(text, [f1, f2])
    assert "{{PII_EMAIL_1}}" in tokenized
    assert "{{PII_EMAIL_2}}" in tokenized
    assert len(mapping) == 2


def test_tokenize_empty_findings_returns_original():
    """No findings -> text unchanged, empty mapping."""
    text = "Hello world"
    tokenized, mapping = tokenize_text(text, [])
    assert tokenized == text
    assert mapping == {}


def test_tokenize_non_pii_findings_ignored():
    """Secret/injection findings are not tokenized (they trigger block instead)."""
    text = "key sk-abcdefghijklmnopqrstuvwx123456"
    secret = _finding_for(text, "SECRET_OPENAI_KEY", "sk-abcdefghijklmnopqrstuvwx123456")
    secret.type = "secret"
    secret.severity = "high"

    tokenized, mapping = tokenize_text(text, [secret])
    assert tokenized == text
    assert mapping == {}


# ---------------------------------------------------------------------------
# Restore
# ---------------------------------------------------------------------------

def test_restore_single_token():
    """Restore one token -> original value."""
    text = "Your email is {{PII_EMAIL_1}}."
    mapping = {"{{PII_EMAIL_1}}": "john@acme.com"}

    restored = restore_text(text, mapping)
    assert restored == "Your email is john@acme.com."


def test_restore_multiple_tokens():
    """Restore multiple tokens in one response."""
    text = "{{PII_PERSON_NAME_1}}'s email is {{PII_EMAIL_1}}."
    mapping = {
        "{{PII_PERSON_NAME_1}}": "John Smith",
        "{{PII_EMAIL_1}}": "john@acme.com",
    }

    restored = restore_text(text, mapping)
    assert restored == "John Smith's email is john@acme.com."


def test_restore_unknown_token_unchanged():
    """Tokens not in mapping are left untouched — no crash."""
    text = "Hello {{UNKNOWN_TOKEN_99}}"
    restored = restore_text(text, {"{{PII_EMAIL_1}}": "x@y.com"})
    assert restored == "Hello {{UNKNOWN_TOKEN_99}}"


def test_restore_empty_mapping_returns_original():
    """Empty mapping -> text unchanged."""
    text = "No tokens here"
    restored = restore_text(text, {})
    assert restored == text


def test_restore_same_token_multiple_times():
    """Same token appearing twice -> both restored."""
    text = "{{PII_EMAIL_1}} is the same as {{PII_EMAIL_1}}"
    restored = restore_text(text, {"{{PII_EMAIL_1}}": "john@acme.com"})
    assert restored == "john@acme.com is the same as john@acme.com"


# ---------------------------------------------------------------------------
# Round-trip
# ---------------------------------------------------------------------------

def test_round_trip_restores_original():
    """tokenize -> restore -> original text exactly."""
    text = "My name is John Smith and email is john@acme.com"
    f1 = _finding_for(text, "PII_PERSON_NAME", "John Smith")
    f2 = _finding_for(text, "PII_EMAIL", "john@acme.com")

    tokenized, mapping = tokenize_text(text, [f1, f2])
    ai_response = f"Sure, {tokenized}."
    restored = restore_text(ai_response, mapping)
    assert restored == f"Sure, {text}."


# ---------------------------------------------------------------------------
# is_tokenized helper
# ---------------------------------------------------------------------------

def test_is_tokenized_true():
    """Text with tokens returns True."""
    assert is_tokenized("Hello {{PII_EMAIL_1}}") is True


def test_is_tokenized_false():
    """Plain text returns False."""
    assert is_tokenized("Hello world") is False