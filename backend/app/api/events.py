"""
PromptEdge — Events API (Admin/Analyst)

Endpoints:
  GET  /api/events                      -> list audit events (paginated, filterable)
  PATCH /api/events/{event_id}/verdict  -> analyst marks confirmed_threat / false_positive
                                          If false_positive -> auto-create scoped exception

Auth: JWT Bearer required. Any logged-in user (admin or analyst) can read.
Only admin can create exceptions.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.authentication.dependencies import get_current_user
from app.database.database import get_db
from app.database.models import AuditEvent, User
from app.security.exceptions import create_exception

router = APIRouter(prefix="/api/events", tags=["events"])


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class EventResponse(BaseModel):
    id: int
    timestamp: str
    client_id: Optional[str]
    action: str
    reason: str
    risk_level: str
    risk_score: float
    findings_count: int
    rules_applied: str
    alert_emitted: bool
    model: Optional[str]
    latency_ms: Optional[float]
    request_id: Optional[str]
    analyst_verdict: Optional[str]
    analyst_note: Optional[str]


class VerdictRequest(BaseModel):
    verdict: str  # "confirmed_threat" or "false_positive"
    note: Optional[str] = None
    # When verdict == "false_positive", optionally create a scoped exception
    create_exception: bool = True
    exception_days: int = 7


# ---------------------------------------------------------------------------
# List events
# ---------------------------------------------------------------------------

@router.get("", response_model=list[EventResponse])
def list_events(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    action_filter: Optional[str] = Query(default=None, description="filter by action"),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """List recent audit events. Newest first."""
    q = db.query(AuditEvent).order_by(AuditEvent.id.desc())
    if action_filter:
        q = q.filter(AuditEvent.action == action_filter)
    rows = q.offset(offset).limit(limit).all()
    return [
        EventResponse(
            id=r.id,
            timestamp=r.timestamp.isoformat() if r.timestamp else "",
            client_id=r.client_id,
            action=r.action,
            reason=r.reason,
            risk_level=r.risk_level,
            risk_score=r.risk_score,
            findings_count=r.findings_count,
            rules_applied=r.rules_applied,
            alert_emitted=r.alert_emitted,
            model=r.model,
            latency_ms=r.latency_ms,
            request_id=r.request_id,
            analyst_verdict=r.analyst_verdict,
            analyst_note=r.analyst_note,
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Analyst verdict
# ---------------------------------------------------------------------------

@router.patch("/{event_id}/verdict")
def set_verdict(
    event_id: int,
    request: VerdictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Record the analyst's verdict on an audit event.

    - verdict="confirmed_threat": marks the event as confirmed; no exception.
    - verdict="false_positive": marks the event as false positive AND
      (if create_exception=True and any exceptionable rule was applied)
      creates a scoped, expiring exception for that client + rule.

    Only the current client's exceptions are created — not global.
    """
    allowed = ("confirmed_threat", "false_positive", "inconclusive")
    if request.verdict not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"verdict must be one of: {', '.join(allowed)}",
        )

    event = db.query(AuditEvent).filter(AuditEvent.id == event_id).first()
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    event.analyst_verdict = request.verdict
    event.analyst_note = request.note
    db.commit()
    db.refresh(event)

    created_exceptions = []
    if (
        request.verdict == "false_positive"
        and request.create_exception
        and event.client_id
    ):
        # Only exception-able rules become exceptions
        from app.security.policy_engine import _EXCEPTABLE_RULES

        rules = [r.strip() for r in event.rules_applied.split(",") if r.strip()]
        for rule_id in rules:
            if rule_id in _EXCEPTABLE_RULES:
                exc = create_exception(
                    db,
                    client_id=event.client_id,
                    rule_id=rule_id,
                    reason=f"false positive on event {event.id}",
                    created_by=current_user.username,
                    days=request.exception_days,
                )
                created_exceptions.append(
                    {"id": exc.id, "rule_id": exc.rule_id, "expires_at": exc.expires_at.isoformat()}
                )

    return {
        "event_id": event.id,
        "verdict": event.analyst_verdict,
        "note": event.analyst_note,
        "exceptions_created": created_exceptions,
    }
@router.get("/{event_id}/evidence")
def get_event_evidence(
    event_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Return sanitized evidence records for one event (Step 22A)."""
    from app.database.models import EventEvidence

    event = db.query(AuditEvent).filter(AuditEvent.id == event_id).first()
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    rows = (
        db.query(EventEvidence)
        .filter(EventEvidence.event_id == event_id)
        .order_by(EventEvidence.id)
        .all()
    )
    return [
        {
            "id": r.id,
            "detector": r.detector,
            "category": r.category,
            "rule_id": r.rule_id,
            "inspection_stage": r.inspection_stage,
            "masked_snippet": r.masked_snippet,
            "start_offset": r.start_offset,
            "end_offset": r.end_offset,
            "confidence": r.confidence,
        }
        for r in rows
    ]