
"""
PromptEdge — Stats API (Admin/Analyst)

Endpoints:
  GET /api/stats/summary  -> aggregated dashboard counts
  GET /api/stats/timeline -> hourly event counts

Used by the React dashboard to show:
- Total events
- Events by action
- Events by risk level
- Events awaiting analyst review
- Confirmed threats
- False positives
- Active exceptions
- Hourly traffic activity
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.authentication.dependencies import get_current_user
from app.database.database import get_db
from app.database.models import AuditEvent, User
from app.security.exceptions import list_active_exceptions


router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/summary")
def summary(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Return aggregated counts for dashboard KPIs."""

    total_events = (
        db.query(func.count(AuditEvent.id)).scalar() or 0
    )

    # Events by action
    action_rows = (
        db.query(AuditEvent.action, func.count(AuditEvent.id))
        .group_by(AuditEvent.action)
        .all()
    )

    by_action = {
        action: int(count)
        for action, count in action_rows
    }

    # Events by risk level
    risk_rows = (
        db.query(AuditEvent.risk_level, func.count(AuditEvent.id))
        .group_by(AuditEvent.risk_level)
        .all()
    )

    by_risk = {
        risk: int(count)
        for risk, count in risk_rows
    }

    # Events awaiting analyst review
    unreviewed = (
        db.query(func.count(AuditEvent.id))
        .filter(AuditEvent.analyst_verdict.is_(None))
        .scalar()
        or 0
    )

    # Confirmed threats
    confirmed = (
        db.query(func.count(AuditEvent.id))
        .filter(
            AuditEvent.analyst_verdict == "confirmed_threat"
        )
        .scalar()
        or 0
    )

    # False positives
    false_positives = (
        db.query(func.count(AuditEvent.id))
        .filter(
            AuditEvent.analyst_verdict == "false_positive"
        )
        .scalar()
        or 0
    )

    # Active exceptions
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


@router.get("/timeline")
def timeline(
    hours: int = 24,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """
    Return hourly event counts for the last N hours.

    Default: 24 hours
    Maximum: 30 days

    Returns a list of:
    {
        "hour": "YYYY-MM-DD HH:00",
        "total": N,
        "block": N,
        "allow": N,
        "tokenize": N,
        "redact": N
    }
    """

    # Clamp hours to a reasonable range
    hours = max(1, min(hours, 24 * 30))

    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=hours)

    # Retrieve events within the requested time range
    events = (
        db.query(AuditEvent.timestamp, AuditEvent.action)
        .filter(AuditEvent.timestamp >= since)
        .all()
    )

    # Group events into hourly buckets
    buckets: dict[str, dict[str, int]] = {}

    for ts, action in events:

        # Handle timezone-naive database timestamps
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)

        key = ts.strftime("%Y-%m-%d %H:00")

        if key not in buckets:
            buckets[key] = {
                "total": 0,
                "block": 0,
                "allow": 0,
                "tokenize": 0,
                "redact": 0,
            }

        buckets[key]["total"] += 1

        if action in buckets[key]:
            buckets[key][action] += 1

    # Fill empty hours to create a continuous chart
    result = []

    start_hour = since.replace(
        minute=0,
        second=0,
        microsecond=0,
    )

    end_hour = now.replace(
        minute=0,
        second=0,
        microsecond=0,
    )

    cursor = start_hour

    while cursor <= end_hour:

        key = cursor.strftime("%Y-%m-%d %H:00")

        bucket = buckets.get(
            key,
            {
                "total": 0,
                "block": 0,
                "allow": 0,
                "tokenize": 0,
                "redact": 0,
            },
        )

        result.append({
            "hour": key,
            "total": bucket["total"],
            "block": bucket["block"],
            "allow": bucket["allow"],
            "tokenize": bucket["tokenize"],
            "redact": bucket["redact"],
        })

        cursor += timedelta(hours=1)

    return result

@router.get("/rules")
def top_rules(
    limit: int = 5,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """
    Return top triggered security rules by occurrence count.

    Each audit event may have multiple rules in `rules_applied` (comma-separated).
    This endpoint splits them, counts, and returns the top N.

    Returns: list of {rule_id, count}
    """
    from collections import Counter

    rows = db.query(AuditEvent.rules_applied).filter(
        AuditEvent.rules_applied != "",
        AuditEvent.rules_applied.isnot(None),
    ).all()

    counter: Counter[str] = Counter()
    for (rules_str,) in rows:
        if not rules_str:
            continue
        for r in rules_str.split(","):
            r = r.strip()
            if r:
                counter[r] += 1

    top = counter.most_common(max(1, min(limit, 20)))
    return [{"rule_id": r, "count": c} for r, c in top]