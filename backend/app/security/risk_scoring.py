"""
PromptEdge — Risk Scoring Engine

Aggregates findings from detection engines (prompt_inspection + dlp_engine)
into a single risk assessment: score (0.0-1.0), level, and reasons.

Design (paper §5, §9):
- Rule-based, explainable (no ML yet — optional ML comes later)
- Every score traces to specific findings ("reasons" list)
- Level thresholds: low < 0.3, medium 0.3-0.69, high >= 0.7
  (threshold from settings.default_risk_threshold)

Context-aware PII tiers (Step 21A):
- Count PII occurrences (findings with type="pii"):
    * 0  -> 0.0   (no PII)
    * 1  -> 0.2   (single soft identifier) -> allow + alert
    * 2-4 -> 0.6  (combination) -> redact + alert
    * 5+ -> 0.85  (bundle) -> block + alert
- High-severity secret / prompt-injection overrides: score = 0.9 (block)

Honest limitation: distinct PII count uses finding count. Duplicate
occurrences of the same value are counted separately (future improvement:
dedupe by raw matched text).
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
    pii_count: int = 0                 # NEW (Step 21A)


# ---------------------------------------------------------------------------
# Scoring rules
# ---------------------------------------------------------------------------

def _score_from_findings(findings: List[Finding]) -> float:
    """
    Compute a raw risk score from findings.

    Rules (Step 21A — context-aware PII tiers):
    - Any 'high' severity finding (secret / injection) -> 0.9
    - PII count:
        * 5+ PII findings -> 0.85 (bundle -> block)
        * 2-4 PII findings -> 0.6 (combination -> redact)
        * 1 PII finding -> 0.2 (single soft identifier -> allow + alert)
    - No findings -> 0.0
    """
    if not findings:
        return 0.0

    high = sum(1 for f in findings if f.severity == "high")
    pii = sum(1 for f in findings if f.type == "pii")

    if high > 0:
        return 0.9

    if pii >= 5:
        return 0.85
    if pii >= 2:
        return 0.6
    if pii == 1:
        return 0.2

    # Findings exist but neither high-severity nor PII (shouldn't normally happen)
    return 0.1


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
    pii_count = sum(1 for f in findings if f.type == "pii")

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

    if pii_count >= 5:
        reasons.append("pii_bundle_detected")
    elif pii_count >= 2:
        reasons.append("pii_combination_detected")
    elif pii_count == 1:
        reasons.append("single_pii_detected")

    return reasons or ["findings_present"]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_risk(findings: List[Finding]) -> RiskAssessment:
    """
    Aggregate findings into a RiskAssessment.
    """
    score = _score_from_findings(findings)
    level = _level_from_score(score)
    reasons = _reasons_from_findings(findings)

    high = sum(1 for f in findings if f.severity == "high")
    medium = sum(1 for f in findings if f.severity == "medium")
    pii = sum(1 for f in findings if f.type == "pii")

    return RiskAssessment(
        score=score,
        level=level,
        reasons=reasons,
        finding_count=len(findings),
        high_count=high,
        medium_count=medium,
        pii_count=pii,
    )