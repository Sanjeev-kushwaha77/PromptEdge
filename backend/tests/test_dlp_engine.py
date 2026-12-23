"""
Tests: dlp_engine — Presidio PII detection (layer 1)

Each test maps to paper claims:
  §3.1 Objective: "Detect ... personal information"
  §5: layered inspection (Presidio = layer 1)
  §12: privacy — masked preview, no full PII leaked

Test classes:
- Positive: email, phone, person name detected
- Negative: safe text returns empty
- Privacy: masked preview does not leak full PII
- Finding shape: consistent with prompt_inspection Finding
"""

from app.security.dlp_engine import inspect_pii


# ---------------------------------------------------------------------------
# Positive detection
# ---------------------------------------------------------------------------

def test_detects_email():
    """An email address should be flagged as PII_EMAIL."""
    text = "Contact me at john.doe@example.com for details."
    findings = inspect_pii(text)

    rule_ids = [f.rule_id for f in findings]
    assert "PII_EMAIL" in rule_ids


def test_detects_phone_number():
    """A phone number should be flagged as PII_PHONE."""
    text = "Call me at +91 98765 43210 tomorrow."
    findings = inspect_pii(text)

    rule_ids = [f.rule_id for f in findings]
    assert "PII_PHONE" in rule_ids


def test_detects_person_name():
    """A person name should be flagged as PII_PERSON_NAME."""
    text = "My name is John Smith and I need help."
    findings = inspect_pii(text)

    rule_ids = [f.rule_id for f in findings]
    assert "PII_PERSON_NAME" in rule_ids


# ---------------------------------------------------------------------------
# Negative detection
# ---------------------------------------------------------------------------

def test_safe_text_returns_empty():
    """Ordinary business text with no PII should produce no findings."""
    text = "What is the weather in Mumbai tomorrow?"
    findings = inspect_pii(text)
    assert findings == []


def test_empty_text_returns_empty():
    """Empty input should not crash and should return no findings."""
    assert inspect_pii("") == []


# ---------------------------------------------------------------------------
# Privacy: masked preview
# ---------------------------------------------------------------------------

def test_masked_preview_does_not_leak_full_email():
    """The matched_preview must not contain the full email address."""
    email = "john.doe@example.com"
    text = f"Contact {email}"
    findings = inspect_pii(text)

    email_findings = [f for f in findings if f.rule_id == "PII_EMAIL"]
    assert len(email_findings) >= 1

    f = email_findings[0]
    assert email not in f.matched_preview
    assert "***" in f.matched_preview


# ---------------------------------------------------------------------------
# Finding shape consistency with prompt_inspection
# ---------------------------------------------------------------------------

def test_finding_has_required_fields():
    """Finding must carry rule_id, type, severity, start, end."""
    text = "Email: jane@example.com"
    findings = inspect_pii(text)

    assert len(findings) >= 1
    f = findings[0]
    assert f.type == "pii"            # <-- key difference from secret engine
    assert f.severity == "medium"     # <-- PII severity is medium
    assert f.start >= 0
    assert f.end > f.start
    assert f.rule_id.startswith("PII_")