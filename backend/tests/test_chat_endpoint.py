"""
Tests: /api/chat endpoint — end-to-end gateway pipeline.

NOTE: /api/chat now requires X-API-Key (Step 19).
These tests use a fixture that creates a test client in the DB and
provides its API key via the `auth_headers` fixture.
"""

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import generate_api_key, hash_api_key
from app.core.config import settings
from app.database.database import SessionLocal
from app.database.models import AuditEvent, Client
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    """Force AI_PROVIDER=mock in every chat test — tests never hit Ollama."""
    monkeypatch.setattr(settings, "ai_provider", "mock")


@pytest.fixture
def auth_headers():
    """
    Create a test client in DB with a unique client_id, return X-API-Key header.
    Cleans up the client (and its audit rows) on teardown.
    """
    raw_key = generate_api_key()
    client_id = f"pytest-{raw_key[:16]}"
    db = SessionLocal()
    try:
        test_client = Client(
            client_id=client_id,
            name="Pytest Client",
            api_key_hash=hash_api_key(raw_key),
            allowed_models="*",
            is_active=True,
        )
        db.add(test_client)
        db.commit()
    finally:
        db.close()

    yield {"X-API-Key": raw_key, "client_id": client_id}

    # Teardown — cleanup
    db = SessionLocal()
    try:
        db.query(AuditEvent).filter(AuditEvent.client_id == client_id).delete()
        db.query(Client).filter(Client.client_id == client_id).delete()
        db.commit()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Allow path
# ---------------------------------------------------------------------------

def test_safe_prompt_is_allowed(auth_headers):
    """A normal business prompt should be allowed with a mock response."""
    response = client.post(
        "/api/chat",
        json={"prompt": "What is the weather in Mumbai tomorrow?"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "allow"
    assert data["alert_emitted"] is False
    assert data["findings_count"] == 0
    assert data["response"] is not None
    assert "[mock-ai]" in data["response"]


# ---------------------------------------------------------------------------
# Block path (secret)
# ---------------------------------------------------------------------------

def test_secret_prompt_is_blocked(auth_headers):
    """A prompt containing an API key should be blocked with 403."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Use this key: sk-" + "a" * 30},
        headers=auth_headers,
    )

    assert response.status_code == 403
    detail = response.json()["detail"]
    assert detail["action"] == "block"
    assert detail["risk_level"] == "high"
    assert "BLOCK_ON_SECRET" in detail["rules_applied"]


# ---------------------------------------------------------------------------
# Redact path (PII) + async alert flag
# ---------------------------------------------------------------------------

def test_single_pii_prompt_is_allowed_with_alert(auth_headers):
    """
    Step 21A: a prompt with ONE email -> allow + alert (single soft identifier).
    AI response is returned; alert_emitted is True.
    """
    response = client.post(
        "/api/chat",
        json={"prompt": "Contact me at john.doe@example.com please"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "allow"
    assert data["alert_emitted"] is True
    assert data["reason"] == "single_pii_detected"
    assert data["response"] is not None

# ---------------------------------------------------------------------------
# Validation errors
# ---------------------------------------------------------------------------

def test_empty_prompt_returns_422(auth_headers):
    """Empty prompt fails Pydantic validation (min_length=1)."""
    response = client.post(
        "/api/chat",
        json={"prompt": ""},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_too_long_prompt_returns_422(auth_headers):
    """Prompt over 10000 chars fails Pydantic validation (max_length)."""
    response = client.post(
        "/api/chat",
        json={"prompt": "a" * 10001},
        headers=auth_headers,
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Response shape
# ---------------------------------------------------------------------------

def test_response_shape_has_required_fields(auth_headers):
    """Allowed response should carry all documented fields."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Hello there"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    data = response.json()

    for field in (
        "action",
        "response",
        "findings_count",
        "risk_level",
        "risk_score",
        "alert_emitted",
        "rules_applied",
        "reason",
    ):
        assert field in data, f"missing field: {field}"


# ---------------------------------------------------------------------------
# Response-leak path (Step 15)
# ---------------------------------------------------------------------------

def test_response_leak_returns_502(monkeypatch, auth_headers):
    """
    If the AI response leaks a secret, the gateway must block it with 502.

    We monkeypatch call_mock_provider inside chat.py to return a leaking
    response for this test only — the real mock adapter stays clean.
    """
    from app.api import chat as chat_module
    from app.providers.base import ProviderResponse

    def _leaking_provider(prompt: str) -> ProviderResponse:
        return ProviderResponse(
            content="Here is a leaked key: sk-" + "z" * 30,
            provider="mock",
            model="mock-leak-test",
            finish_reason="stop",
        )

    monkeypatch.setattr(chat_module, "call_mock_provider", _leaking_provider)

    response = client.post(
        "/api/chat",
        json={"prompt": "Tell me something safe"},
        headers=auth_headers,
    )

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["action"] == "block"
    assert detail["reason"] == "response_leak_detected"
    assert "BLOCK_ON_SECRET" in detail["rules_applied"]