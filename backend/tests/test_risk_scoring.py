"""
Tests: risk_scoring — aggregate findings into a risk assessment.

Maps to paper claims:
  §9: "retains individual findings for explanation"
  §11: policy actions driven by risk level
  §5: baseline rule-based scoring (no ML yet)

Test classes:
- Scoring rules (high / medium / low / none)
- Level mapping (threshold behavior)
- Explanation (reasons list)
"""

from app.security.prompt_inspection import Finding
from app.security.risk_scoring import RiskAssessment, calculate_risk


# ---------------------------------------------------------------------------
# Helpers — make synthetic findings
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
# Scoring rules
# ---------------------------------------------------------------------------

def test_no_findings_score_zero():
    """Empty findings → score 0.0 and level low."""
    result = calculate_risk([])
    assert result.score == 0.0
    assert result.level == "low"
    assert result.finding_count == 0


def test_high_severity_gives_high_score():
    """A secret finding → score 0.9 and level high."""
    result = calculate_risk([_secret_finding()])
    assert result.score == 0.9
    assert result.level == "high"
    assert result.high_count == 1


def test_two_medium_findings_give_medium_score():
    """Two PII findings → score 0.6 and level medium."""
    result = calculate_risk([_pii_finding(), _pii_finding("PII_PHONE")])
    assert result.score == 0.6
    assert result.level == "medium"
    assert result.medium_count == 2


def test_one_medium_finding_gives_medium_score():
    """One PII finding → score 0.4 and level medium."""
    result = calculate_risk([_pii_finding()])
    assert result.score == 0.4
    assert result.level == "medium"


# ---------------------------------------------------------------------------
# Explanations
# ---------------------------------------------------------------------------

def test_reasons_explain_secret():
    """Reasons should mention the specific secret type detected."""
    result = calculate_risk([_secret_finding("SECRET_OPENAI_KEY")])
    assert "openai_api_key_detected" in result.reasons
    assert "high_severity_finding_present" in result.reasons


def test_reasons_explain_pii():
    """Reasons should mention PII when PII is detected."""
    result = calculate_risk([_pii_finding()])
    assert "pii_detected" in result.reasons


def test_no_findings_reason():
    """Empty findings → reasons = ['no_findings']."""
    result = calculate_risk([])
    assert result.reasons == ["no_findings"]


# ---------------------------------------------------------------------------
# Finding counts
# ---------------------------------------------------------------------------

def test_counts_are_accurate():
    """Counts should reflect how many high/medium findings exist."""
    findings = [_secret_finding(), _pii_finding(), _pii_finding("PII_PHONE")]
    result = calculate_risk(findings)
    assert result.finding_count == 3
    assert result.high_count == 1
    assert result.medium_count == 2