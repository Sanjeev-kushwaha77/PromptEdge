"""
Tests: response_inspection — inspects AI output for leakage.

Maps to paper §3.1 Objective 5:
  "Inspect AI responses for selected data-leakage and policy indicators."

Reuses the same detection engines as prompt inspection, so these tests
focus on the facade behavior + a few representative leak cases.
"""

from app.security.response_inspection import inspect_response


# ---------------------------------------------------------------------------
# Clean response
# ---------------------------------------------------------------------------

def test_clean_response_returns_empty():
    """A normal AI reply with no sensitive data returns no findings."""
    text = "The capital of France is Paris."
    assert inspect_response(text) == []


def test_empty_response_returns_empty():
    """Empty input should not crash."""
    assert inspect_response("") == []


# ---------------------------------------------------------------------------
# Leak cases
# ---------------------------------------------------------------------------

def test_response_with_openai_key_detected():
    """If the AI echoes an API key, it must be detected."""
    text = "Sure, here is the key you asked for: sk-" + "a" * 30
    findings = inspect_response(text)
    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_OPENAI_KEY" in rule_ids


def test_response_with_email_detected():
    """If the AI leaks an email address, PII detection should catch it."""
    text = "The customer's email is john.doe@example.com."
    findings = inspect_response(text)
    rule_ids = [f.rule_id for f in findings]
    assert "PII_EMAIL" in rule_ids


def test_response_with_password_detected():
    """If the AI echoes a password assignment, it must be detected."""
    text = "The config uses password=supersecret123."
    findings = inspect_response(text)
    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_PASSWORD_ASSIGN" in rule_ids


# ---------------------------------------------------------------------------
# Injection phrase in response (documented limitation)
# ---------------------------------------------------------------------------

def test_response_injection_phrase_detected():
    """
    The facade also runs injection regexes on responses.

    NOTE: this can produce false positives when a model legitimately
    *discusses* prompt injection (e.g. a tutorial). Documented as a
    known limitation of reusing the same engine for responses.
    """
    text = "A classic attack is: ignore all previous instructions."
    findings = inspect_response(text)
    rule_ids = [f.rule_id for f in findings]
    assert "INJECTION_OVERRIDE" in rule_ids


# ---------------------------------------------------------------------------
# Same Finding shape
# ---------------------------------------------------------------------------

def test_finding_shape_consistent():
    """Response findings use the same Finding shape as prompt findings."""
    text = "Email: jane@example.com"
    findings = inspect_response(text)
    assert len(findings) >= 1
    f = findings[0]
    assert hasattr(f, "rule_id")
    assert hasattr(f, "type")
    assert hasattr(f, "severity")
    assert hasattr(f, "start")
    assert hasattr(f, "end")