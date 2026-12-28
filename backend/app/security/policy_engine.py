"""
PromptEdge — Policy Engine

Maps detection findings + risk assessment into a concrete action:
    allow / block / redact / alert

Design (paper §9 step 5, §11 policy examples):
- Rule-based, configurable, auditable
- Precedence (tested):
    1. prompt-injection -> block + alert_emitted=True
    2. high-severity secret -> block (alert_emitted=False — high confidence)
    3. PII bundle (>=5) -> block + alert_emitted=True
    4. PII combination (2-4) -> tokenize + alert (cloud/mock)
                              -> allow + alert (local ollama — Step 21D)
    5. single PII (1) -> allow + alert_emitted=True   [Step 21A: soft tier]
    6. high risk level (no secret/PII) -> alert + alert_emitted=True
    7. low risk -> allow

Step 21A note:
- Single PII is now `allow` + alert (was `redact`). Rationale: one soft
  identifier (one email, one name) is normal business context; we audit
  it for deferred analyst review rather than blocking/redacting.
- 5+ PII findings -> `block` (strict): an identifying bundle is treated
  as high-risk, even before tokenization (Step 21C).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Literal

from app.security.prompt_inspection import Finding
from app.security.risk_scoring import RiskAssessment, calculate_risk
from app.core.config import settings


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

Action = Literal["allow", "block", "redact", "tokenize", "alert"]


@dataclass
class PolicyDecision:
    """The result of applying policy to a set of findings."""

    action: Action
    reason: str
    rules_applied: List[str] = field(default_factory=list)
    risk: RiskAssessment | None = None
    findings: List[Finding] = field(default_factory=list)
    alert_emitted: bool = False


# ---------------------------------------------------------------------------
# Policy rules
# ---------------------------------------------------------------------------

def _has_high_severity(findings: List[Finding]) -> bool:
    return any(f.severity == "high" for f in findings)


def _has_pii(findings: List[Finding]) -> bool:
    return any(f.type == "pii" for f in findings)


def _has_secret(findings: List[Finding]) -> bool:
    return any(f.type == "secret" for f in findings)


def _has_prompt_injection(findings: List[Finding]) -> bool:
    return any(f.type == "prompt_injection" for f in findings)


def _pii_count(findings: List[Finding]) -> int:
    return sum(1 for f in findings if f.type == "pii")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def evaluate_policy(
    findings: List[Finding],
    risk: RiskAssessment | None = None,
) -> PolicyDecision:
    """
    Decide an action for the given findings.

    If `risk` is not provided, it is calculated from `findings`.
    """
    if risk is None:
        risk = calculate_risk(findings)

    # Rule 1: prompt-injection -> block (attack attempt, high priority)
    if _has_prompt_injection(findings):
        return PolicyDecision(
            action="block",
            reason="prompt_injection_detected",
            rules_applied=["BLOCK_ON_PROMPT_INJECTION"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 2: high-severity secret -> block immediately
    if _has_high_severity(findings):
        rules = []
        if _has_secret(findings):
            rules.append("BLOCK_ON_SECRET")
        if _has_pii(findings):
            rules.append("BLOCK_ON_HIGH_RISK_PII")
        return PolicyDecision(
            action="block",
            reason="high_severity_finding",
            rules_applied=rules or ["BLOCK_ON_HIGH_RISK"],
            risk=risk,
            findings=findings,
            alert_emitted=False,
        )

    # Rule 3: PII bundle (>=5) -> block (strict) + alert
    pii_n = _pii_count(findings)
    if pii_n >= 5:
        return PolicyDecision(
            action="block",
            reason="pii_bundle_detected",
            rules_applied=["BLOCK_ON_PII_BUNDLE"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 4: PII combination (2-4) — Step 21C + 21D
    # Provider-trust-aware:
    # - Local (ollama): data stays in perimeter -> allow + alert (no tokenize)
    # - Cloud/mock (untrusted): data leaves -> tokenize + alert
    if pii_n >= 2:
        is_local_provider = settings.ai_provider == "ollama"
        if is_local_provider:
            return PolicyDecision(
                action="allow",
                reason="pii_combination_local_provider",
                rules_applied=["ALLOW_ON_PII_COMBINATION_LOCAL_PROVIDER"],
                risk=risk,
                findings=findings,
                alert_emitted=True,
            )
        return PolicyDecision(
            action="tokenize",
            reason="pii_combination_detected",
            rules_applied=["TOKENIZE_ON_PII_COMBINATION"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 5: single PII (1) -> allow + alert (soft tier, Step 21A)
    if pii_n == 1:
        return PolicyDecision(
            action="allow",
            reason="single_pii_detected",
            rules_applied=["ALLOW_WITH_ALERT_ON_SINGLE_PII"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 6: high risk level (no secret/PII) -> alert
    if risk.level == "high":
        return PolicyDecision(
            action="alert",
            reason="high_risk_without_secret_or_pii",
            rules_applied=["ALERT_ON_HIGH_RISK"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 7: low risk -> allow
    return PolicyDecision(
        action="allow",
        reason="no_risky_findings",
        rules_applied=[],
        risk=risk,
        findings=findings,
        alert_emitted=False,
    )