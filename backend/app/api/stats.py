"""
PromptEdge — Stats API (Admin/Analyst)

Endpoints:
  GET /api/stats/summary -> aggregated counts for the dashboard

Used by the React dashboard to show KPIs:
- total events
- by action (allow/block/tokenize/redact)
- by risk level (low/medium/high)
- events awaiting analyst review (analyst_verdict IS NULL)
- confirmed threats
- active exceptions
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.authentication.dependencies import get_current_user
from app.database.database import get_db
from app.database.models import AuditEvent, PolicyException, User
from app.security.exceptions import list_active_exceptions

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/summary")
def summary(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Return aggregated counts for dashboard KPIs."""
    total_events = db.query(func.count(AuditEvent.id)).scalar() or 0

    # By action
    action_rows = (
        db.query(AuditEvent.action, func.count(AuditEvent.id))
        .group_by(AuditEvent.action)
        .all()
    )
    by_action = {a: int(c) for a, c in action_rows}

    # By risk level
    risk_rows = (
        db.query(AuditEvent.risk_level, func.count(AuditEvent.id))
        .group_by(AuditEvent.risk_level)
        .all()
    )
    by_risk = {r: int(c) for r, c in risk_rows}

    unreviewed = (
        db.query(func.count(AuditEvent.id))
        .filter(AuditEvent.analyst_verdict.is_(None))
        .scalar()
        or 0
    )
    confirmed = (
        db.query(func.count(AuditEvent.id))
        .filter(AuditEvent.analyst_verdict == "confirmed_threat")
        .scalar()
        or 0
    )
    false_positives = (
        db.query(func.count(AuditEvent.id))
        .filter(AuditEvent.analyst_verdict == "false_positive")
        .scalar()
        or 0
    )

    active_exceptions = len(list_active_exceptions(db))

    return {
        "total_events": int(total_events),
        "by_action": by_action,
        "by_risk_level": by_risk,
        "unreviewed": int(unreviewed),
        "confirmed_threats": int(confirmed),
        "false_positives": int(false_positives),
        "active_exceptions": int(active_exceptions),
    }