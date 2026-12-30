"""
Tests: session-aware PII aggregation (Step 21B).

Maps to paper claims:
  §3.1: detect suspicious multi-request PII patterns
  §11: block identifiable bundles
  Future-proofs: slow-drip exfiltration defense (stateless gateway gap)

Scenarios verified:
1. Slow-drip: 1 PII per prompt across 3 prompts -> 3rd prompt triggers bundle -> block
2. Same PII twice -> not blocked (not distinct)
3. Distinct PII types across prompts sum up
4. No session_id -> no tracking (backward compat)
5. Expired session -> treated fresh
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import generate_api_key, hash_api_key
from app.core.config import settings
from app.database.database import SessionLocal
from app.database.models import AuditEvent, Client, Session as SessionModel
from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    """Force AI_PROVIDER=mock in every session test."""
    monkeypatch.setattr(settings, "ai_provider", "mock")


@pytest.fixture
def auth_headers():
    """Create a test client in DB, return X-API-Key header."""
    raw_key = generate_api_key()
    client_id = f"pytest-session-{raw_key[:16]}"
    db = SessionLocal()
    try:
        db.add(
            Client(
                client_id=client_id,
                name="Pytest Session Client",
                api_key_hash=hash_api_key(raw_key),
                allowed_models="*",
                is_active=True,
            )
        )
        db.commit()
    finally:
        db.close()
    yield {"X-API-Key": raw_key, "client_id": client_id}

    # Cleanup — client + its audit events
    db = SessionLocal()
    try:
        db.query(AuditEvent).filter(AuditEvent.client_id == client_id).delete()
        db.query(Client).filter(Client.client_id == client_id).delete()
        db.commit()
    finally:
        db.close()


def _cleanup_session(session_id: str):
    db = SessionLocal()
    try:
        db.query(SessionModel).filter(SessionModel.session_id == session_id).delete()
        db.commit()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Slow-drip scenario
# ---------------------------------------------------------------------------

def test_slow_drip_blocks_on_third_pii_type(auth_headers):
    """
    Attacker sends 1 PII per prompt in same session:
      Prompt 1: name  -> allow (1 PII in session)
      Prompt 2: email -> allow (2 PII types in session, still under bundle threshold)
      Prompt 3: phone -> block (3 PII types -> bundle threshold)
    """
    session_id = "test-slowdrip-001"
    _cleanup_session(session_id)
    headers = {"X-API-Key": auth_headers["X-API-Key"]}

    try:
        # Prompt 1: name only -> allow + alert (single PII)
        r1 = client.post(
            "/api/chat",
            json={
                "prompt": "My name is John Smith and I need help.",
                "session_id": session_id,
            },
            headers=headers,
        )
        assert r1.status_code == 200
        assert r1.json()["action"] == "allow"

        # Prompt 2: email only -> still allow (session now has 2 types, < 3 threshold)
        r2 = client.post(
            "/api/chat",
            json={
                "prompt": "Please email me at john.doe@example.com about the order.",
                "session_id": session_id,
            },
            headers=headers,
        )
        assert r2.status_code == 200
        assert r2.json()["action"] == "allow"

        # Prompt 3: phone only -> BLOCK (session now has 3 distinct PII types -> bundle)
        r3 = client.post(
            "/api/chat",
            json={
                "prompt": "Call me at +91 98765 43210 tomorrow.",
                "session_id": session_id,
            },
            headers=headers,
        )
        assert r3.status_code == 403
        detail = r3.json()["detail"]
        assert detail["action"] == "block"
        assert "BLOCK_ON_SESSION_PII_BUNDLE" in detail["rules_applied"]

    finally:
        _cleanup_session(session_id)


# ---------------------------------------------------------------------------
# Same PII type twice — not blocked
# ---------------------------------------------------------------------------

def test_same_pii_type_repeated_not_blocked(auth_headers):
    """Two prompts with the same PII type (email) -> not a bundle."""
    session_id = "test-samepii-002"
    _cleanup_session(session_id)
    headers = {"X-API-Key": auth_headers["X-API-Key"]}

    try:
        r1 = client.post(
            "/api/chat",
            json={
                "prompt": "Email me at john.doe@example.com",
                "session_id": session_id,
            },
            headers=headers,
        )
        assert r1.status_code == 200

        r2 = client.post(
            "/api/chat",
            json={
                "prompt": "Also email jane.doe@example.com",
                "session_id": session_id,
            },
            headers=headers,
        )
        assert r2.status_code == 200
        # Same PII type (PII_EMAIL) twice -> session still has only 1 distinct type
        assert r2.json()["action"] != "block"

    finally:
        _cleanup_session(session_id)


# ---------------------------------------------------------------------------
# No session_id -> no tracking (backward compat)
# ---------------------------------------------------------------------------

def test_no_session_id_no_tracking(auth_headers):
    """Without session_id, no session tracking occurs."""
    headers = {"X-API-Key": auth_headers["X-API-Key"]}

    r = client.post(
        "/api/chat",
        json={"prompt": "Email me at john.doe@example.com"},
        headers=headers,
    )
    assert r.status_code == 200
    # Single PII without session -> allow + alert (Step 21A behavior)
    assert r.json()["action"] == "allow"


# ---------------------------------------------------------------------------
# Expired session — fresh start
# ---------------------------------------------------------------------------

def test_expired_session_treated_as_fresh(auth_headers):
    """A session older than 10 min is treated as fresh (no bundle)."""
    session_id = "test-expired-003"
    _cleanup_session(session_id)
    headers = {"X-API-Key": auth_headers["X-API-Key"]}

    try:
        # Seed a session manually with old timestamp + 3 PII types
        db = SessionLocal()
        try:
            old_time = datetime.now(timezone.utc) - timedelta(minutes=20)
            db.add(
                SessionModel(
                    session_id=session_id,
                    pii_types='["PII_EMAIL", "PII_PHONE", "PII_PERSON_NAME"]',
                    created_at=old_time,
                    last_seen=old_time,
                )
            )
            db.commit()
        finally:
            db.close()

        # New prompt with single PII -> should NOT be blocked (old session expired)
        r = client.post(
            "/api/chat",
            json={
                "prompt": "Email me at john.doe@example.com",
                "session_id": session_id,
            },
            headers=headers,
        )
        assert r.status_code == 200
        assert r.json()["action"] == "allow"

    finally:
        _cleanup_session(session_id)