"""
Tests: prompt_inspection — secret detection engine (baseline)

Each test maps to a paper claim:
  §3.1 Objective: "Detect sensitive information such as API keys,
  passwords and personal information"
  §11 Policy examples: "Recognised API key or access token in prompt"

Test classes:
- Positive detection (each secret type)
- Negative detection (safe text returns empty)
- Privacy: masked preview must not leak the full secret
"""

from app.security.prompt_inspection import Finding, inspect_prompt


# ---------------------------------------------------------------------------
# Positive detection
# ---------------------------------------------------------------------------

def test_detects_openai_key():
    """A sk- style key should be flagged as SECRET_OPENAI_KEY."""
    text = "Please use this key: sk-abcdefghijklmnopqrstuvwx123456"
    findings = inspect_prompt(text)

    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_OPENAI_KEY" in rule_ids


def test_detects_github_token():
    """A ghp_ token should be flagged as SECRET_GITHUB_TOKEN."""
    token = "ghp_" + "a" * 36
    text = f"My GitHub token is {token}"
    findings = inspect_prompt(text)

    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_GITHUB_TOKEN" in rule_ids


def test_detects_aws_access_key():
    """An AKIA key should be flagged as SECRET_AWS_ACCESS_KEY."""
    text = "AWS key: AKIAIOSFODNN7EXAMPLE"
    findings = inspect_prompt(text)

    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_AWS_ACCESS_KEY" in rule_ids


def test_detects_password_assignment():
    """password=value should be flagged as SECRET_PASSWORD_ASSIGN."""
    text = "Here is my config: password=supersecret123"
    findings = inspect_prompt(text)

    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_PASSWORD_ASSIGN" in rule_ids


def test_detects_bearer_token():
    """Bearer <token> should be flagged as SECRET_BEARER_TOKEN."""
    text = "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def"
    findings = inspect_prompt(text)

    rule_ids = [f.rule_id for f in findings]
    assert "SECRET_BEARER_TOKEN" in rule_ids


# ---------------------------------------------------------------------------
# Negative detection
# ---------------------------------------------------------------------------

def test_safe_text_returns_empty():
    """Ordinary business text should produce no findings."""
    text = "What is the weather in Mumbai tomorrow?"
    findings = inspect_prompt(text)
    assert findings == []


def test_empty_text_returns_empty():
    """Empty input should not crash and should return no findings."""
    assert inspect_prompt("") == []


def test_word_password_without_value_not_flagged():
    """The word 'password' alone (no assignment) should not trigger."""
    text = "How do I reset my password?"
    findings = inspect_prompt(text)
    assert findings == []


# ---------------------------------------------------------------------------
# Privacy: masked preview
# ---------------------------------------------------------------------------

def test_masked_preview_does_not_leak_full_secret():
    """The matched_preview must not contain the full matched secret."""
    secret = "sk-" + "x" * 30
    text = f"Use {secret}"
    findings = inspect_prompt(text)

    assert len(findings) == 1
    f = findings[0]
    assert secret not in f.matched_preview
    assert "***" in f.matched_preview


def test_finding_has_required_fields():
    """Finding must carry rule_id, type, severity, start, end."""
    text = "password=secret123"
    findings = inspect_prompt(text)

    assert len(findings) == 1
    f = findings[0]
    assert f.type == "secret"
    assert f.severity in ("high", "medium", "low")
    assert f.start >= 0
    assert f.end > f.start