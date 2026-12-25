"""
PromptEdge — Session Tracker (Step 21B)

Tracks PII types seen across multiple prompts in a single chat session.

Purpose (slow-drip exfiltration defense):
- A session that accumulates 3+ distinct PII types across prompts is
  treated as an identifying profile -> policy blocks subsequent prompts.

Design:
- Sliding window: session entries older than 10 minutes are ignored.
- Privacy: stores ONLY PII *types* (rule_id like "PII_EMAIL"), never
  raw values or prompt text (paper §12).
- Optional: if client doesn't send session_id, no tracking (backward compat).

Public API:
- update_session_pii(db, session_id, pii_rule_ids) -> list[str]
    Upserts the session with the new PII types merged; returns the full
    list of distinct PII types currently in the session.
- get_session_pii_types(db, session_id) -> list[str]
    Reads the current PII types for a session (respecting the 10-min window).
- cleanup_expired_sessions(db) -> int
    Deletes sessions older than the window; returns count deleted.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy.orm import Session as DBSession

from app.database.models import Session as SessionModel


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SESSION_WINDOW_MINUTES = 10


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _is_expired(last_seen: datetime) -> bool:
    """Return True if the session is older than the window."""
    # Normalize naive datetimes (from DB without tz) to UTC
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)
    return (_utcnow() - last_seen) > timedelta(minutes=SESSION_WINDOW_MINUTES)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_session_pii_types(db: DBSession, session_id: str) -> List[str]:
    """
    Return the current PII types for `session_id`.

    Returns [] if no session exists or the session is expired.
    """
    if not session_id:
        return []

    row = db.query(SessionModel).filter(SessionModel.session_id == session_id).first()
    if row is None:
        return []

    if _is_expired(row.last_seen):
        # Session expired — treat as empty (do not return old types)
        return []

    try:
        types = json.loads(row.pii_types) if row.pii_types else []
    except (ValueError, TypeError):
        types = []

    return list(types) if isinstance(types, list) else []


def update_session_pii(
    db: DBSession,
    session_id: str,
    pii_rule_ids: List[str],
) -> List[str]:
    """
    Merge `pii_rule_ids` into the session's stored PII types.

    - If the session doesn't exist -> creates it.
    - If the session is expired -> resets it (treats as fresh session).
    - Returns the full distinct list of PII types currently in session.

    Note: commits the DB transaction.
    """
    if not session_id:
        return list(pii_rule_ids)

    now = _utcnow()
    row = db.query(SessionModel).filter(SessionModel.session_id == session_id).first()

    if row is None:
        # New session — start fresh
        new_types = sorted(set(pii_rule_ids))
        row = SessionModel(
            session_id=session_id,
            pii_types=json.dumps(new_types),
            created_at=now,
            last_seen=now,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return new_types

    if _is_expired(row.last_seen):
        # Expired -> reset the session (fresh window)
        new_types = sorted(set(pii_rule_ids))
        row.pii_types = json.dumps(new_types)
        row.created_at = now
        row.last_seen = now
        db.commit()
        db.refresh(row)
        return new_types

    # Active session -> merge
    try:
        existing = json.loads(row.pii_types) if row.pii_types else []
    except (ValueError, TypeError):
        existing = []

    merged = sorted(set(existing) | set(pii_rule_ids))
    row.pii_types = json.dumps(merged)
    row.last_seen = now
    db.commit()
    db.refresh(row)
    return merged


def cleanup_expired_sessions(db: DBSession) -> int:
    """
    Delete sessions older than the window. Returns count deleted.

    Can be called manually (script) or on a schedule. For prototype we
    rely on the lazy expiry check in get/update; this helper is optional.
    """
    cutoff = _utcnow() - timedelta(minutes=SESSION_WINDOW_MINUTES)
    # SQLAlchemy handles naive/tz comparison; be defensive with a range delete
    q = db.query(SessionModel).filter(SessionModel.last_seen < cutoff)
    count = q.count()
    q.delete(synchronize_session=False)
    db.commit()
    return count