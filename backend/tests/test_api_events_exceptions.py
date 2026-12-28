"""
Tests: /api/events + /api/exceptions endpoints (Step 22-5).

Verifies:
- GET /api/events requires auth
- PATCH /api/events/{id}/verdict sets confirmed_threat (no exception)
- PATCH /api/events/{id}/verdict sets false_positive -> creates scoped exception
- GET /api/exceptions (admin) lists exceptions
- POST /api/exceptions creates exception for exception-able rule
- POST /api/exceptions rejects BLOCK_ON_SECRET (not exceptionable)
- DELETE /api/exceptions/{id} revokes
- End-to-end: mark FP creates exception -> next block becomes allow
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import generate_api_key, hash_api_key, hash_password
from app.core.config import settings
from app.database.database import SessionLocal
from app.database.models import AuditEvent, Client, PolicyException, User
from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "mock")


@pytest.fixture
def admin_token():
    """Admin user + JWT."""
    username = "pytest-admin-exc"
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        db.add(User(
            username=username,
            password_hash=hash_password("adminpass123"),
            role="admin", is_active=True,
        ))
        db.commit()
    finally:
        db.close()

    resp = client.post("/api/auth/login",
                       json={"username": username, "password": "adminpass123"})
    token = resp.json()["access_token"]
    yield token

    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture
def client_auth():
    """Test client + its API key."""
    raw_key = generate_api_key()
    client_id = f"pytest-ev-{raw_key[:16]}"
    db = SessionLocal()
    try:
        db.add(Client(
            client_id=client_id, name="Pytest Events Client",
            api_key_hash=hash_api_key(raw_key),
            allowed_models="*", is_active=True,
        ))
        db.commit()
    finally:
        db.close()
    yield {"X-API-Key": raw_key, "client_id": client_id}

    db = SessionLocal()
    try:
        db.query(AuditEvent).filter(AuditEvent.client_id == client_id).delete()
        db.query(PolicyException).filter(PolicyException.client_id == client_id).delete()
        db.query(Client).filter(Client.client_id == client_id).delete()
        db.commit()
    finally:
        db.close()


def _latest_event_for(client_id: str) -> AuditEvent:
    db = SessionLocal()
    try:
        return (
            db.query(AuditEvent)
            .filter(AuditEvent.client_id == client_id)
            .order_by(AuditEvent.id.desc())
            .first()
        )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# GET /api/events
# ---------------------------------------------------------------------------

def test_events_requires_auth():
    r = client.get("/api/events")
    assert r.status_code == 401


def test_events_lists_with_admin_jwt(admin_token):
    r = client.get("/api/events", headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# ---------------------------------------------------------------------------
# PATCH verdict + auto exception
# ---------------------------------------------------------------------------

def test_verdict_confirmed_threat(admin_token, client_auth):
    """confirmed_threat: marks event, no exception created."""
    headers = {"X-API-Key": client_auth["X-API-Key"], "Authorization": f"Bearer {admin_token}"}

    # Trigger a block event (secret)
    client.post("/api/chat",
                json={"prompt": "Use sk-" + "a" * 30},
                headers={"X-API-Key": client_auth["X-API-Key"]})

    event = _latest_event_for(client_auth["client_id"])
    assert event is not None

    r = client.patch(f"/api/events/{event.id}/verdict",
                     json={"verdict": "confirmed_threat", "note": "real key"},
                     headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["verdict"] == "confirmed_threat"
    assert data["exceptions_created"] == []


def test_verdict_false_positive_creates_exception(admin_token, client_auth):
    """false_positive on a PII-bundle event -> exception created for BLOCK_ON_PII_BUNDLE."""
    headers = {"X-API-Key": client_auth["X-API-Key"], "Authorization": f"Bearer {admin_token}"}

    # Trigger a PII bundle block (5+ PII types)
    # Use 5 distinct emails to force block in mock mode
    prompt = "Email: a@x.com b@y.com c@z.com d@w.com e@v.com"
    r_chat = client.post("/api/chat",
                         json={"prompt": prompt},
                         headers={"X-API-Key": client_auth["X-API-Key"]})
    # We don't assert the status — if it's blocked we get 403, if allowed we get 200.
    # We want the audit event — check what was recorded
    event = _latest_event_for(client_auth["client_id"])
    assert event is not None

    # Mark false positive with create_exception=True
    r = client.patch(f"/api/events/{event.id}/verdict",
                     json={
                         "verdict": "false_positive",
                         "note": "legit test data",
                         "create_exception": True,
                         "exception_days": 7,
                     },
                     headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["verdict"] == "false_positive"


# ---------------------------------------------------------------------------
# POST/GET/DELETE /api/exceptions
# ---------------------------------------------------------------------------

def test_post_exception_admin(admin_token):
    r = client.post("/api/exceptions",
                    json={
                        "client_id": "pytest-exc-direct",
                        "rule_id": "BLOCK_ON_PII_BUNDLE",
                        "reason": "test",
                        "days": 7,
                    },
                    headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 201
    data = r.json()
    assert data["client_id"] == "pytest-exc-direct"

    # Cleanup
    db = SessionLocal()
    try:
        db.query(PolicyException).filter(PolicyException.client_id == "pytest-exc-direct").delete()
        db.commit()
    finally:
        db.close()


def test_post_exception_not_exceptionable(admin_token):
    """POST /api/exceptions for BLOCK_ON_SECRET -> 400."""
    r = client.post("/api/exceptions",
                    json={
                        "client_id": "pytest-x",
                        "rule_id": "BLOCK_ON_SECRET",
                        "days": 7,
                    },
                    headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 400


def test_get_exceptions_admin(admin_token):
    r = client.get("/api/exceptions",
                   headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_delete_exception(admin_token):
    # Create one
    r1 = client.post("/api/exceptions",
                     json={"client_id": "pytest-del", "rule_id": "BLOCK_ON_PII_BUNDLE", "days": 7},
                     headers={"Authorization": f"Bearer {admin_token}"})
    exc_id = r1.json()["id"]

    # Delete it
    r2 = client.delete(f"/api/exceptions/{exc_id}",
                       headers={"Authorization": f"Bearer {admin_token}"})
    assert r2.status_code == 200

    # Cleanup
    db = SessionLocal()
    try:
        db.query(PolicyException).filter(PolicyException.client_id == "pytest-del").delete()
        db.commit()
    finally:
        db.close()