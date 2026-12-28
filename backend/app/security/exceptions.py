"""
PromptEdge — Scoped Policy Exceptions (Step 22)

When an analyst marks an audit event as `false_positive`, the system can
create a scoped, expiring exception that allows the specific rule for the
specific client until `expires_at`.

Design (paper — false-positive mitigation):
- Scoped: client_id + rule_id (no global rule disabling)
- Expiring: expires_at enforced (analyst must re-approve)
- Auditable: created_by + reason recorded
- Checked by policy engine before deciding

Public API:
- find_active_exception(db, client_id, rule_id) -> PolicyException | None
- list_active_exceptions(db, client_id=None) -> list[PolicyException]
- create_exception(db, client_id, rule_id, reason, created_by, days=7) -> PolicyException
- revoke_exception(db, exception_id) -> bool
- cleanup_expired_exceptions(db) -> int
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy.orm import Session as DBSession

from app.database.models import PolicyException


DEFAULT_EXCEPTION_DAYS = 7


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _is_active(exc: PolicyException) -> bool:
    """Return True if the exception is active and not expired."""
    if not exc.is_active:
        return False
    expires = exc.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    return expires > _utcnow()


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def find_active_exception(
    db: DBSession,
    client_id: str,
    rule_id: str,
) -> Optional[PolicyException]:
    """
    Return the most recent active (non-expired) exception matching
    client_id + rule_id, or None.
    """
    if not client_id or not rule_id:
        return None

    rows = (
        db.query(PolicyException)
        .filter(
            PolicyException.client_id == client_id,
            PolicyException.rule_id == rule_id,
            PolicyException.is_active == True,  # noqa: E712
        )
        .order_by(PolicyException.expires_at.desc())
        .all()
    )
    for row in rows:
        if _is_active(row):
            return row
    return None


def list_active_exceptions(
    db: DBSession,
    client_id: Optional[str] = None,
) -> List[PolicyException]:
    """List all active, non-expired exceptions (optionally for a client)."""
    q = db.query(PolicyException).filter(PolicyException.is_active == True)  # noqa: E712
    if client_id:
        q = q.filter(PolicyException.client_id == client_id)
    rows = q.order_by(PolicyException.expires_at.desc()).all()
    return [r for r in rows if _is_active(r)]


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def create_exception(
    db: DBSession,
    *,
    client_id: str,
    rule_id: str,
    reason: str | None = None,
    created_by: str | None = None,
    days: int = DEFAULT_EXCEPTION_DAYS,
) -> PolicyException:
    """
    Create a new scoped exception. Returns the persisted PolicyException.

    Caller is responsible for validating that the rule_id is one that can
    be excepted (e.g. secrets/injection should NOT be exception-able in
    production — this is enforced by the API layer in Step 22-3).
    """
    now = _utcnow()
    exc = PolicyException(
        client_id=client_id,
        rule_id=rule_id,
        reason=reason,
        created_by=created_by,
        created_at=now,
        expires_at=now + timedelta(days=days),
        is_active=True,
    )
    db.add(exc)
    db.commit()
    db.refresh(exc)
    return exc


def revoke_exception(db: DBSession, exception_id: int) -> bool:
    """Set is_active=False for the exception. Returns True if found+revoked."""
    row = db.query(PolicyException).filter(PolicyException.id == exception_id).first()
    if row is None:
        return False
    row.is_active = False
    db.commit()
    return True


def cleanup_expired_exceptions(db: DBSession) -> int:
    """Mark expired exceptions inactive. Returns count updated."""
    now = _utcnow()
    rows = (
        db.query(PolicyException)
        .filter(
            PolicyException.is_active == True,  # noqa: E712
            PolicyException.expires_at < now,
        )
        .all()
    )
    for r in rows:
        r.is_active = False
    if rows:
        db.commit()
    return len(rows)