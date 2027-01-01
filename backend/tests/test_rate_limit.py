"""
Tests: rate limiting middleware (Step 25).

Verifies:
- Requests under limit (30/min default) → all allowed
- Request over limit → 429 Too Many Requests
- 429 includes Retry-After header
- Different API keys have independent limits
- RATE_LIMIT_PER_MINUTE=0 disables limiting

Strategy:
- Monkeypatch settings.rate_limit_per_minute to a small number (e.g., 3)
  so we can hit the limit quickly without 30+ requests.
- Each test uses a fresh pytest-{random} client → fresh rate bucket.
- Rate limit state is cleared between tests via fixture (del _rate_buckets).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import generate_api_key, hash_api_key
from app.core.config import settings
from app.database.database import SessionLocal
from app.database.models import AuditEvent, Client
from app.main import app, _rate_buckets

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "mock")


@pytest.fixture(autouse=True)
def _clear_rate_buckets():
    """Clear in-memory rate limit buckets before/after each test."""
    _rate_buckets.clear()
    yield
    _rate_buckets.clear()


@pytest.fixture
def make_client():
    """Factory fixture — create a test client, return headers + client_id."""
    created = []

    def _create():
        raw_key = generate_api_key()
        client_id = f"pytest-rl-{raw_key[:16]}"
        db = SessionLocal()
        try:
            db.add(Client(
                client_id=client_id,
                name="Pytest Rate Limit Client",
                api_key_hash=hash_api_key(raw_key),
                allowed_models="*",
                is_active=True,
            ))
            db.commit()
        finally:
            db.close()
        created.append(client_id)
        return {"X-API-Key": raw_key, "client_id": client_id}

    yield _create

    # Cleanup
    db = SessionLocal()
    try:
        for cid in created:
            db.query(AuditEvent).filter(AuditEvent.client_id == cid).delete()
            db.query(Client).filter(Client.client_id == cid).delete()
        db.commit()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_under_limit_allows_requests(make_client, monkeypatch):
    """3 requests under a 5/min limit → all 200."""
    monkeypatch.setattr(settings, "rate_limit_per_minute", 5)
    headers = make_client()

    for i in range(3):
        r = client.post(
            "/api/chat",
            json={"prompt": f"Hello {i}"},
            headers=headers,
        )
        assert r.status_code == 200, f"Request {i} got {r.status_code}"


def test_over_limit_returns_429(make_client, monkeypatch):
    """2nd request under a 1/min limit → 429."""
    monkeypatch.setattr(settings, "rate_limit_per_minute", 1)
    headers = make_client()

    # First request → OK
    r1 = client.post("/api/chat", json={"prompt": "Hello"}, headers=headers)
    assert r1.status_code == 200

    # Second request → rate limited
    r2 = client.post("/api/chat", json={"prompt": "Hello again"}, headers=headers)
    assert r2.status_code == 429
    assert "rate limit" in r2.json()["detail"].lower()


def test_429_includes_retry_after_header(make_client, monkeypatch):
    """429 response must include Retry-After header."""
    monkeypatch.setattr(settings, "rate_limit_per_minute", 1)
    headers = make_client()

    client.post("/api/chat", json={"prompt": "Hello"}, headers=headers)
    r = client.post("/api/chat", json={"prompt": "Hello 2"}, headers=headers)
    assert r.status_code == 429
    assert "Retry-After" in r.headers
    assert r.headers["Retry-After"] == "60"


def test_different_clients_independent(make_client, monkeypatch):
    """Client A hits its limit; Client B still allowed (independent buckets)."""
    monkeypatch.setattr(settings, "rate_limit_per_minute", 1)
    headers_a = make_client()
    headers_b = make_client()

    # A hits its limit
    assert client.post("/api/chat", json={"prompt": "A1"}, headers=headers_a).status_code == 200
    assert client.post("/api/chat", json={"prompt": "A2"}, headers=headers_a).status_code == 429

    # B still works (its own bucket)
    assert client.post("/api/chat", json={"prompt": "B1"}, headers=headers_b).status_code == 200


def test_rate_limit_disabled_when_zero(make_client, monkeypatch):
    """RATE_LIMIT_PER_MINUTE=0 disables the limiter."""
    monkeypatch.setattr(settings, "rate_limit_per_minute", 0)
    headers = make_client()

    # Send more than usual — all should pass
    for i in range(5):
        r = client.post("/api/chat", json={"prompt": f"Hello {i}"}, headers=headers)
        assert r.status_code == 200, f"Request {i} got {r.status_code} (limiter should be disabled)"