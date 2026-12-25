"""
PromptEdge — Audit Logging

Writes metadata-only audit records for every /api/chat decision.

Paper §12 (privacy by default):
- NO raw prompt text is stored.
- NO raw AI response text is stored.
- NO matched secret/PII values (even masked previews) are stored.
- Only metadata: who, when, what action, risk level/score, rules, timing.

Usage (from a route):
    record_audit_event(
        db=db,
        client_id=client.client_id,
        action=decision.action,
        reason=decision.reason,
        risk_level=risk.level,
        risk_score=risk.score,
        findings_count=len(findings),
        rules_applied=decision.rules_applied,
        alert_emitted=decision.alert_emitted,
        model=request.model,
        latency_ms=elapsed_ms,
        request_id=request_id,
    )
"""

from __future__ import annotations

from typing import List

from sqlalchemy.orm import Session

from app.database.models import AuditEvent


def record_audit_event(
    db: Session,
    *,
    client_id: str | None,
    action: str,
    reason: str,
    risk_level: str,
    risk_score: float,
    findings_count: int,
    rules_applied: List[str],
    alert_emitted: bool,
    model: str | None = None,
    latency_ms: float | None = None,
    request_id: str | None = None,
) -> AuditEvent:
    """
    Persist a metadata-only audit row and commit.

    Returns the created AuditEvent (caller can inspect if needed).
    """
    event = AuditEvent(
        client_id=client_id,
        action=action,
        reason=reason,
        risk_level=risk_level,
        risk_score=risk_score,
        findings_count=findings_count,
        rules_applied=",".join(rules_applied) if rules_applied else "",
        alert_emitted=alert_emitted,
        model=model,
        latency_ms=latency_ms,
        request_id=request_id,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event