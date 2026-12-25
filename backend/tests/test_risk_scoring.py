"""
Tests: risk_scoring — aggregate findings into a risk assessment.

Maps to paper claims:
  §9: "retains individual findings for explanation"
  §11: policy actions driven by risk level
  §5: baseline rule-based scoring (no ML yet)

Step 21A (context-aware PII tiers):
  - 1 PII -> 0.2 (low) -> allow + alert
  - 2-4 PII -> 0.6 (medium) -> redact + alert
  - 5+ PII -> 0.85 (high) -> block + alert
"""

from app.security.prompt_inspection import Finding
from app.security.risk_scoring import calculate_risk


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
# Score tiers
# ---------------------------------------------------------------------------

def test_no_findings_score_zero():
    """Empty findings -> score 0.0 and level low."""
    result = calculate_risk([])
    assert result.score == 0.0
    assert result.level == "low"
    assert result.finding_count == 0
    assert result.pii_count == 0


def test_high_severity_gives_high_score():
    """A secret finding -> score 0.9 and level high."""
    result = calculate_risk([_secret_finding()])
    assert result.score == 0.9
    assert result.level == "high"
    assert result.high_count == 1


def test_prompt_injection_gives_high_score():
    """An injection finding -> score 0.9 and level high."""
    result = calculate_risk([_injection_finding()])
    assert result.score == 0.9
    assert result.level == "high"


def test_single_pii_gives_low_score():
    """Step 21A: 1 PII -> score 0.2 (low) -> policy will allow+alert."""
    result = calculate_risk([_pii_finding()])
    assert result.score == 0.2
    assert result.level == "low"
    assert result.pii_count == 1


def test_two_pii_gives_medium_score():
    """Step 21A: 2 PII -> score 0.6 (medium) -> policy will redact+alert."""
    result = calculate_risk([_pii_finding(), _pii_finding("PII_PHONE")])
    assert result.score == 0.6
    assert result.level == "medium"
    assert result.pii_count == 2


def test_four_pii_gives_medium_score():
    """Step 21A: 4 PII -> still 0.6 (medium) -> redact+alert."""
    findings = [_pii_finding("PII_EMAIL"), _pii_finding("PII_PHONE"),
                _pii_finding("PII_PERSON_NAME"), _pii_finding("PII_IP_ADDRESS")]
    result = calculate_risk(findings)
    assert result.score == 0.6
    assert result.level == "medium"
    assert result.pii_count == 4


def test_five_pii_gives_high_score():
    """Step 21A: 5+ PII -> score 0.85 (high) -> policy will block."""
    findings = [_pii_finding() for _ in range(5)]
    result = calculate_risk(findings)
    assert result.score == 0.85
    assert result.level == "high"
    assert result.pii_count == 5


# ---------------------------------------------------------------------------
# Reasons
# ---------------------------------------------------------------------------

def test_reasons_explain_secret():
    """Reasons should mention the specific secret type detected."""
    result = calculate_risk([_secret_finding("SECRET_OPENAI_KEY")])
    assert "openai_api_key_detected" in result.reasons
    assert "high_severity_finding_present" in result.reasons


def test_reasons_explain_single_pii():
    """Step 21A: single PII reason is 'single_pii_detected'."""
    result = calculate_risk([_pii_finding()])
    assert "single_pii_detected" in result.reasons


def test_reasons_explain_pii_combination():
    """Step 21A: 2-4 PII reason is 'pii_combination_detected'."""
    result = calculate_risk([_pii_finding(), _pii_finding("PII_PHONE")])
    assert "pii_combination_detected" in result.reasons


def test_reasons_explain_pii_bundle():
    """Step 21A: 5+ PII reason is 'pii_bundle_detected'."""
    result = calculate_risk([_pii_finding() for _ in range(5)])
    assert "pii_bundle_detected" in result.reasons


def test_no_findings_reason():
    """Empty findings -> reasons = ['no_findings']."""
    result = calculate_risk([])
    assert result.reasons == ["no_findings"]


# ---------------------------------------------------------------------------
# Counts
# ---------------------------------------------------------------------------

def test_counts_are_accurate():
    """Counts should reflect high/medium/pii totals."""
    findings = [_secret_finding(), _pii_finding(), _pii_finding("PII_PHONE")]
    result = calculate_risk(findings)
    assert result.finding_count == 3
    assert result.high_count == 1
    assert result.pii_count == 2