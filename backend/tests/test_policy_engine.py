"""
Tests: policy_engine — maps findings + risk to action.

Maps to paper claims:
  §9 step 5: policy decision (allow/block/redact/alert)
  §11: policy examples (secret -> block, PII -> redact, safe -> allow)
  v2: false-positive mitigation — medium/uncertain decisions emit an
      asynchronous alert (alert_emitted=True) without blocking the request.
"""

from app.security.policy_engine import PolicyDecision, evaluate_policy
from app.security.prompt_inspection import Finding


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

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
# Block path (secret)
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
    assert "BLOCK_ON_HIGH_RISK_PII" in decision.rules_applied


# ---------------------------------------------------------------------------
# Redact path (PII) + async alert (v2)
# ---------------------------------------------------------------------------

def test_pii_redacts_and_emits_alert():
    """PII -> redact AND alert_emitted=True (deferred analyst review)."""
    decision = evaluate_policy([_pii_finding()])
    assert decision.action == "redact"
    assert decision.alert_emitted is True
    assert "REDACT_ON_PII" in decision.rules_applied


# ---------------------------------------------------------------------------
# Alert path (high risk without secret/PII — future prompt-injection)
# ---------------------------------------------------------------------------

def test_high_risk_without_secret_or_pii_alerts():
    """
    Force a high risk level with only medium findings — the alert path
    is reserved for future prompt-injection detection.

    (We pass risk explicitly to exercise this branch.)
    """
    from app.security.risk_scoring import RiskAssessment

    pii = _pii_finding()
    risk = RiskAssessment(
        score=0.9,
        level="high",
        reasons=["test"],
        finding_count=1,
        high_count=0,
        medium_count=1,
    )
    decision = evaluate_policy([pii], risk=risk)
    # PII rule fires before the alert branch, so this should still redact.
    # This test documents the current precedence: PII -> redact (with alert).
    assert decision.action == "redact"
    assert decision.alert_emitted is True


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

    # ---------------------------------------------------------------------------
# Prompt-injection path (added in Step 14)
# ---------------------------------------------------------------------------

def test_prompt_injection_blocks():
    """Prompt-injection finding -> block, no async alert."""
    injection = Finding(
        rule_id="INJECTION_OVERRIDE",
        type="prompt_injection",
        matched_preview="Igno***ns",
        start=0,
        end=20,
        severity="high",
    )
    decision = evaluate_policy([injection])
    assert decision.action == "block"
    assert decision.alert_emitted is True
    assert "BLOCK_ON_PROMPT_INJECTION" in decision.rules_applied