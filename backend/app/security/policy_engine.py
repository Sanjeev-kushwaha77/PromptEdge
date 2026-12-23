"""
PromptEdge — Policy Engine

Maps detection findings + risk assessment into a concrete action:
    allow / block / redact / alert

Design (paper §9 step 5, §11 policy examples):
- Policy is rule-based and configurable (not hardcoded to one action)
- Decision carries a reason and the rule IDs applied (auditable)
- Separation: risk_scoring.py assesses risk; this module decides action
- Default policy:
    * prompt-injection -> block (attack attempt, + async alert)
    * high-severity secret -> block (high-confidence)
    * medium risk (PII)    -> redact + async alert
    * low risk             -> allow

False-positive mitigation (v2):
- When a decision is made on medium/uncertain grounds (redact, alert,
  or prompt-injection block), we ALSO mark alert_emitted=True.
- This emits an asynchronous alert event for analyst review (dashboard /
  Wazuh), without blocking the request path.
- Rationale: a wrongly-redacted or wrongly-blocked request can be
  investigated and the rule tuned, without adding user-visible latency.
  This is deferred human review, not synchronous human-in-the-loop.

Precedence (important — tested):
    1. prompt-injection  -> block + alert_emitted=True
    2. high-severity secret -> block (alert_emitted=False)
    3. PII -> redact + alert_emitted=True
    4. high risk without secret/PII/injection -> alert + alert_emitted=True
    5. low risk -> allow
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Literal

from app.security.prompt_inspection import Finding
from app.security.risk_scoring import RiskAssessment, calculate_risk


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

Action = Literal["allow", "block", "redact", "alert"]


@dataclass
class PolicyDecision:
    """The result of applying policy to a set of findings."""

    action: Action
    reason: str
    rules_applied: List[str] = field(default_factory=list)
    risk: RiskAssessment | None = None
    findings: List[Finding] = field(default_factory=list)

    # v2: asynchronous alert flag (deferred analyst review, no blocking)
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

    # Rule 3: PII (medium) -> redact and forward; also emit async alert
    if _has_pii(findings):
        return PolicyDecision(
            action="redact",
            reason="pii_detected",
            rules_applied=["REDACT_ON_PII"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 4: high risk level but no injection/secret/PII
    if risk.level == "high":
        return PolicyDecision(
            action="alert",
            reason="high_risk_without_secret_or_pii",
            rules_applied=["ALERT_ON_HIGH_RISK"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # Rule 5: low risk -> allow
    return PolicyDecision(
        action="allow",
        reason="no_risky_findings",
        rules_applied=[],
        risk=risk,
        findings=findings,
        alert_emitted=False,
    )