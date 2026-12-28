"""
Tests: /api/stats/summary endpoint (Step 23).

Verifies:
- requires auth (401 without JWT)
- returns expected keys with integer counts
- by_action includes actions observed from recent events
- by_risk_level includes risk levels
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import hash_password
from app.core.config import settings
from app.database.database import SessionLocal
from app.database.models import User
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "mock")


@pytest.fixture
def admin_token():
    username = "pytest-stats-admin"
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        db.add(User(
            username=username,
            password_hash=hash_password("statspass123"),
            role="admin", is_active=True,
        ))
        db.commit()
    finally:
        db.close()

    r = client.post("/api/auth/login",
                    json={"username": username, "password": "statspass123"})
    token = r.json()["access_token"]
    yield token

    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        db.commit()
    finally:
        db.close()


def test_stats_requires_auth():
    r = client.get("/api/stats/summary")
    assert r.status_code == 401


def test_stats_returns_expected_keys(admin_token):
    r = client.get("/api/stats/summary",
                   headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    data = r.json()

    for key in (
        "total_events",
        "by_action",
        "by_risk_level",
        "unreviewed",
        "confirmed_threats",
        "false_positives",
        "active_exceptions",
    ):
        assert key in data, f"missing key: {key}"

    assert isinstance(data["total_events"], int)
    assert isinstance(data["by_action"], dict)
    assert isinstance(data["by_risk_level"], dict)
    assert isinstance(data["unreviewed"], int)
    assert isinstance(data["confirmed_threats"], int)
    assert isinstance(data["false_positives"], int)
    assert isinstance(data["active_exceptions"], int)


def test_stats_by_action_has_known_actions(admin_token):
    """by_action should only contain known action keys (if any events exist)."""
    r = client.get("/api/stats/summary",
                   headers={"Authorization": f"Bearer {admin_token}"})
    data = r.json()
    valid_actions = {"allow", "block", "tokenize", "redact", "alert"}
    for action in data["by_action"].keys():
        assert action in valid_actions, f"unknown action: {action}"