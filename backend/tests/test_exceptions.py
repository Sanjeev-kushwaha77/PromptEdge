"""
Tests: scoped, expiring policy exceptions (Step 22).

Verifies:
- create_exception creates active row with expiry
- find_active_exception returns matching (client_id, rule_id) exception
- find_active_exception returns None for wrong client / wrong rule
- expired exception is NOT returned as active
- revoke_exception sets is_active=False
- cleanup_expired_exceptions marks old rows inactive
- _try_apply_exception overrides block -> allow when matching exception exists
- _try_apply_exception does NOT override secrets (only exceptionable rules)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.database.database import SessionLocal
from app.database.models import PolicyException
from app.security.exceptions import (
    cleanup_expired_exceptions,
    create_exception,
    find_active_exception,
    list_active_exceptions,
    revoke_exception,
)
from app.security.policy_engine import (
    PolicyDecision,
    _try_apply_exception,
)
from app.security.prompt_inspection import Finding
from app.security.policy_engine import evaluate_policy


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

TEST_CLIENT = "pytest-exc-client-001"
TEST_RULE = "BLOCK_ON_PII_BUNDLE"


@pytest.fixture(autouse=True)
def _cleanup():
    """Clean any test exception rows before/after each test."""
    def _del():
        db = SessionLocal()
        try:
            db.query(PolicyException).filter(
                PolicyException.client_id.like("pytest-exc-%")
            ).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()

    _del()
    yield
    _del()


# ---------------------------------------------------------------------------
# CRUD basics
# ---------------------------------------------------------------------------

def test_create_exception():
    """create_exception inserts a row with active + expires_at in future."""
    db = SessionLocal()
    try:
        exc = create_exception(
            db, client_id=TEST_CLIENT, rule_id=TEST_RULE,
            reason="test", created_by="admin", days=7,
        )
        assert exc.id is not None
        assert exc.is_active is True
        assert exc.expires_at > datetime.now(timezone.utc)
    finally:
        db.close()


def test_find_active_exception_matches():
    """find_active_exception returns the exception for matching client+rule."""
    db = SessionLocal()
    try:
        create_exception(db, client_id=TEST_CLIENT, rule_id=TEST_RULE, days=7)
        found = find_active_exception(db, TEST_CLIENT, TEST_RULE)
        assert found is not None
        assert found.rule_id == TEST_RULE
    finally:
        db.close()


def test_find_active_exception_wrong_client():
    """No exception for different client."""
    db = SessionLocal()
    try:
        create_exception(db, client_id=TEST_CLIENT, rule_id=TEST_RULE, days=7)
        found = find_active_exception(db, "pytest-exc-other", TEST_RULE)
        assert found is None
    finally:
        db.close()


def test_find_active_exception_wrong_rule():
    """No exception for different rule."""
    db = SessionLocal()
    try:
        create_exception(db, client_id=TEST_CLIENT, rule_id=TEST_RULE, days=7)
        found = find_active_exception(db, TEST_CLIENT, "BLOCK_ON_SECRET")
        assert found is None
    finally:
        db.close()


def test_expired_exception_not_returned():
    """An exception with expires_at in the past is not 'active'."""
    db = SessionLocal()
    try:
        past = datetime.now(timezone.utc) - timedelta(days=1)
        db.add(PolicyException(
            client_id=TEST_CLIENT,
            rule_id=TEST_RULE,
            reason="expired test",
            created_by="admin",
            created_at=past - timedelta(days=8),
            expires_at=past,
            is_active=True,
        ))
        db.commit()
        found = find_active_exception(db, TEST_CLIENT, TEST_RULE)
        assert found is None
    finally:
        db.close()


def test_revoke_exception():
    """revoke_exception sets is_active=False."""
    db = SessionLocal()
    try:
        exc = create_exception(db, client_id=TEST_CLIENT, rule_id=TEST_RULE, days=7)
        ok = revoke_exception(db, exc.id)
        assert ok is True

        # Now find_active_exception returns None
        found = find_active_exception(db, TEST_CLIENT, TEST_RULE)
        assert found is None
    finally:
        db.close()


def test_cleanup_expired_exceptions():
    """cleanup_expired_exceptions marks expired rows inactive."""
    db = SessionLocal()
    try:
        past = datetime.now(timezone.utc) - timedelta(days=1)
        db.add(PolicyException(
            client_id=TEST_CLIENT, rule_id=TEST_RULE,
            created_at=past - timedelta(days=8), expires_at=past,
            is_active=True,
        ))
        db.commit()
        count = cleanup_expired_exceptions(db)
        assert count >= 1
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Policy integration: _try_apply_exception
# ---------------------------------------------------------------------------

def _pii(rule_id="PII_EMAIL"):
    return Finding(rule_id=rule_id, type="pii", matched_preview="***",
                   start=0, end=10, severity="medium")


def test_try_apply_exception_overrides_block():
    """A block decision with a matching exception -> allow + alert."""
    db = SessionLocal()
    try:
        create_exception(db, client_id=TEST_CLIENT, rule_id=TEST_RULE, days=7)

        decision = PolicyDecision(
            action="block",
            reason="pii_bundle_detected",
            rules_applied=[TEST_RULE],
            findings=[_pii() for _ in range(5)],
            alert_emitted=True,
        )

        new_decision = _try_apply_exception(decision, db, TEST_CLIENT)
        assert new_decision.action == "allow"
        assert new_decision.reason == "exception_applied"
        assert TEST_RULE in new_decision.exceptions_applied
        assert new_decision.alert_emitted is True
    finally:
        db.close()


def test_try_apply_exception_does_not_override_secret():
    """Secrets are never excepted — BLOCK_ON_SECRET stays blocked."""
    db = SessionLocal()
    try:
        # Even if someone creates an exception for BLOCK_ON_SECRET, it's not in
        # _EXCEPTABLE_RULES so _try_apply_exception ignores it.
        create_exception(db, client_id=TEST_CLIENT, rule_id="BLOCK_ON_SECRET", days=7)

        decision = PolicyDecision(
            action="block",
            reason="high_severity_finding",
            rules_applied=["BLOCK_ON_SECRET"],
        )

        new_decision = _try_apply_exception(decision, db, TEST_CLIENT)
        assert new_decision.action == "block"
    finally:
        db.close()


def test_try_apply_exception_no_exception_no_change():
    """No exception -> decision unchanged."""
    db = SessionLocal()
    try:
        decision = PolicyDecision(
            action="block", reason="pii_bundle_detected",
            rules_applied=[TEST_RULE],
        )
        new_decision = _try_apply_exception(decision, db, TEST_CLIENT)
        assert new_decision.action == "block"
    finally:
        db.close()


def test_try_apply_exception_no_client_id():
    """Without client_id, exception check is skipped."""
    db = SessionLocal()
    try:
        create_exception(db, client_id=TEST_CLIENT, rule_id=TEST_RULE, days=7)
        decision = PolicyDecision(
            action="block", reason="pii_bundle_detected",
            rules_applied=[TEST_RULE],
        )
        new_decision = _try_apply_exception(decision, db, None)
        assert new_decision.action == "block"
    finally:
        db.close()