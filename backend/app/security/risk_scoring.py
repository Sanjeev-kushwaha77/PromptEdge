"""
PromptEdge — Risk Scoring Engine

Aggregates findings from detection engines (prompt_inspection + dlp_engine)
into a single risk assessment: score (0.0-1.0), level, and reasons.

Design (paper §5, §9):
- Rule-based, explainable (no ML yet — optional ML comes later)
- Every score traces to specific findings ("reasons" list)
- Level thresholds: low < 0.3, medium 0.3-0.69, high >= 0.7
  (threshold from settings.default_risk_threshold)

Why not ML scoring now?
Paper §5: "Optional ML classifier — use only after baseline rules work."
Rule-based scoring is the defensible baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from app.core.config import settings
from app.security.prompt_inspection import Finding


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class RiskAssessment:
    """Aggregated risk assessment for a set of findings."""

    score: float                       # 0.0 - 1.0
    level: str                         # "low" / "medium" / "high"
    reasons: List[str] = field(default_factory=list)
    finding_count: int = 0
    high_count: int = 0
    medium_count: int = 0


# ---------------------------------------------------------------------------
# Scoring rules
# ---------------------------------------------------------------------------

def _score_from_findings(findings: List[Finding]) -> float:
    """
    Compute a raw risk score from findings.

    Rules:
    - Any 'high' severity finding  -> 0.9
    - 2+ 'medium' findings         -> 0.6
    - 1 'medium' finding           -> 0.4
    - No findings                  -> 0.0
    """
    if not findings:
        return 0.0

    high = sum(1 for f in findings if f.severity == "high")
    medium = sum(1 for f in findings if f.severity == "medium")

    if high > 0:
        return 0.9
    if medium >= 2:
        return 0.6
    if medium == 1:
        return 0.4
    return 0.1  # findings exist but low severity only


def _level_from_score(score: float) -> str:
    """Map score to risk level using configurable threshold."""
    threshold = settings.default_risk_threshold  # default 0.7

    if score >= threshold:
        return "high"
    if score >= 0.3:
        return "medium"
    return "low"


def _reasons_from_findings(findings: List[Finding]) -> List[str]:
    """Build human-readable reasons from findings (for audit + explanation)."""
    if not findings:
        return ["no_findings"]

    reasons: List[str] = []
    rule_ids = {f.rule_id for f in findings}

    # Group by rule type for readable reasons
    if any(f.severity == "high" for f in findings):
        reasons.append("high_severity_finding_present")
    if "SECRET_OPENAI_KEY" in rule_ids:
        reasons.append("openai_api_key_detected")
    if "SECRET_GITHUB_TOKEN" in rule_ids:
        reasons.append("github_token_detected")
    if "SECRET_AWS_ACCESS_KEY" in rule_ids:
        reasons.append("aws_access_key_detected")
    if "SECRET_PASSWORD_ASSIGN" in rule_ids:
        reasons.append("password_assignment_detected")
    if "SECRET_BEARER_TOKEN" in rule_ids:
        reasons.append("bearer_token_detected")
    if any(rid.startswith("PII_") for rid in rule_ids):
        reasons.append("pii_detected")

    return reasons or ["findings_present"]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_risk(findings: List[Finding]) -> RiskAssessment:
    """
    Aggregate findings into a RiskAssessment.

    This is the function the policy engine calls after running all
    detection engines (prompt_inspection + dlp_engine).

    Note: this function does NOT decide allow/block — that's the policy
    engine's job. It only assesses risk.
    """
    score = _score_from_findings(findings)
    level = _level_from_score(score)
    reasons = _reasons_from_findings(findings)

    high = sum(1 for f in findings if f.severity == "high")
    medium = sum(1 for f in findings if f.severity == "medium")

    return RiskAssessment(
        score=score,
        level=level,
        reasons=reasons,
        finding_count=len(findings),
        high_count=high,
        medium_count=medium,
    )