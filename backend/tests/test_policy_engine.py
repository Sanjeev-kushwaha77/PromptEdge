"""
Tests: policy_engine — maps findings + risk to action.

Step 21A precedence:
  1. prompt-injection -> block + alert
  2. high-severity secret -> block (alert_emitted=False)
  3. PII bundle (>=5) -> block + alert
  4. PII combination (2-4) -> redact + alert
  5. single PII (1) -> allow + alert
  6. high risk no secret/PII -> alert + alert
  7. low -> allow
"""

from app.security.policy_engine import evaluate_policy
from app.security.prompt_inspection import Finding
import pytest
from app.core.config import settings
@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    """Force AI_PROVIDER=mock in every policy test — provider-trust tests
    explicitly override when needed."""
    monkeypatch.setattr(settings, "ai_provider", "mock")


def _secret_finding(rule_id="SECRET_OPENAI_KEY"):
    return Finding(
        rule_id=rule_id,
        type="secret",
        matched_preview="sk-a***yz",
        start=0,
        end=10,
        severity="high",
    )


def _pii_finding(rule_id="PII_EMAIL"):
    return Finding(
        rule_id=rule_id,
        type="pii",
        matched_preview="joh***om",
        start=0,
        end=10,
        severity="medium",
    )


def _injection_finding(rule_id="INJECTION_OVERRIDE"):
    return Finding(
        rule_id=rule_id,
        type="prompt_injection",
        matched_preview="Igno***ns",
        start=0,
        end=20,
        severity="high",
    )


# ---------------------------------------------------------------------------
# Allow path
# ---------------------------------------------------------------------------

def test_no_findings_allows():
    """No findings -> allow, no alert."""
    decision = evaluate_policy([])
    assert decision.action == "allow"
    assert decision.alert_emitted is False
    assert decision.reason == "no_risky_findings"


# ---------------------------------------------------------------------------
# Block path (secret / injection)
# ---------------------------------------------------------------------------

def test_secret_blocks():
    """High-severity secret -> block, no async alert."""
    decision = evaluate_policy([_secret_finding()])
    assert decision.action == "block"
    assert decision.alert_emitted is False
    assert "BLOCK_ON_SECRET" in decision.rules_applied


def test_secret_plus_pii_blocks():
    """Secret + PII -> still block (secret takes priority)."""
    decision = evaluate_policy([_secret_finding(), _pii_finding()])
    assert decision.action == "block"
    assert "BLOCK_ON_SECRET" in decision.rules_applied


def test_prompt_injection_blocks():
    """Injection -> block + async alert."""
    decision = evaluate_policy([_injection_finding()])
    assert decision.action == "block"
    assert decision.alert_emitted is True
    assert "BLOCK_ON_PROMPT_INJECTION" in decision.rules_applied


# ---------------------------------------------------------------------------
# PII tiers (Step 21A)
# ---------------------------------------------------------------------------

def test_single_pii_allows_with_alert():
    """Step 21A: 1 PII -> allow + alert (soft tier)."""
    decision = evaluate_policy([_pii_finding()])
    assert decision.action == "allow"
    assert decision.alert_emitted is True
    assert decision.reason == "single_pii_detected"
    assert "ALLOW_WITH_ALERT_ON_SINGLE_PII" in decision.rules_applied


def test_two_pii_tokenizes_and_alerts():
    """Step 21C: 2-4 PII -> tokenize + alert (was redact)."""
    decision = evaluate_policy([_pii_finding(), _pii_finding("PII_PHONE")])
    assert decision.action == "tokenize"
    assert decision.alert_emitted is True
    assert decision.reason == "pii_combination_detected"
    assert "TOKENIZE_ON_PII_COMBINATION" in decision.rules_applied


def test_four_pii_tokenizes_and_alerts():
    """Step 21C: 4 PII -> still tokenize + alert (was redact)."""
    findings = [_pii_finding("PII_EMAIL"), _pii_finding("PII_PHONE"),
                _pii_finding("PII_PERSON_NAME"), _pii_finding("PII_IP_ADDRESS")]
    decision = evaluate_policy(findings)
    assert decision.action == "tokenize"
    assert decision.alert_emitted is True


def test_five_pii_blocks_and_alerts():
    """Step 21A: 5+ PII -> block + alert (strict)."""
    findings = [_pii_finding() for _ in range(5)]
    decision = evaluate_policy(findings)
    assert decision.action == "block"
    assert decision.alert_emitted is True
    assert decision.reason == "pii_bundle_detected"
    assert "BLOCK_ON_PII_BUNDLE" in decision.rules_applied


# ---------------------------------------------------------------------------
# Structure / audit
# ---------------------------------------------------------------------------

def test_decision_carries_risk_and_findings():
    """Decision should include risk + findings for audit."""
    f = _pii_finding()
    decision = evaluate_policy([f])
    assert decision.risk is not None
    assert decision.findings == [f]


def test_rules_applied_is_list():
    """rules_applied must always be a list (even if empty)."""
    decision = evaluate_policy([])
    assert isinstance(decision.rules_applied, list)
    assert decision.rules_applied == []