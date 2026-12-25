"""
Tests: audit logging — every /api/chat decision persists metadata to audit_events.

Maps to paper claims:
  §3.1 Objective: generate privacy-conscious security events
  §12: "metadata-only audit records — no raw prompts or responses stored by default"

Tests verify:
- allow / redact / block / response-leak all create audit rows
- fields are populated correctly (action, risk_level, findings_count, request_id, latency)
- PRIVACY: raw prompt text never appears in any audit column
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import generate_api_key, hash_api_key
from app.core.config import settings
from app.database.database import SessionLocal
from app.database.models import AuditEvent, Client
from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _force_mock_provider(monkeypatch):
    """Force AI_PROVIDER=mock in every audit test."""
    monkeypatch.setattr(settings, "ai_provider", "mock")


@pytest.fixture
def auth_headers():
    """Create a test client in DB, return X-API-Key header dict."""
    raw_key = generate_api_key()
    client_id = f"pytest-audit-{raw_key[:16]}"
    db = SessionLocal()
    try:
        db.add(
            Client(
                client_id=client_id,
                name="Pytest Audit Client",
                api_key_hash=hash_api_key(raw_key),
                allowed_models="*",
                is_active=True,
            )
        )
        db.commit()
    finally:
        db.close()
    yield {"X-API-Key": raw_key, "client_id": client_id}

    # Cleanup: remove this client and its audit rows
    db = SessionLocal()
    try:
        db.query(AuditEvent).filter(AuditEvent.client_id == client_id).delete()
        db.query(Client).filter(Client.client_id == client_id).delete()
        db.commit()
    finally:
        db.close()


def _latest_audit_for(client_id: str) -> AuditEvent | None:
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
# allow path
# ---------------------------------------------------------------------------

def test_allow_creates_audit_row(auth_headers):
    """A safe prompt creates an audit row with action='allow'."""
    headers = {"X-API-Key": auth_headers["X-API-Key"]}
    client_id = auth_headers["client_id"]

    response = client.post(
        "/api/chat",
        json={"prompt": "What is the capital of France?"},
        headers=headers,
    )
    assert response.status_code == 200
    request_id = response.json()["request_id"]

    row = _latest_audit_for(client_id)
    assert row is not None
    assert row.action == "allow"
    assert row.request_id == request_id
    assert row.risk_level == "low"
    assert row.findings_count == 0
    assert row.alert_emitted is False
    assert row.latency_ms is not None and row.latency_ms >= 0


# ---------------------------------------------------------------------------
# block path (secret)
# ---------------------------------------------------------------------------

def test_block_creates_audit_row(auth_headers):
    """A secret prompt creates a 403 AND an audit row with action='block'."""
    headers = {"X-API-Key": auth_headers["X-API-Key"]}
    client_id = auth_headers["client_id"]

    response = client.post(
        "/api/chat",
        json={"prompt": "Use this key: sk-" + "a" * 30},
        headers=headers,
    )
    assert response.status_code == 403

    row = _latest_audit_for(client_id)
    assert row is not None
    assert row.action == "block"
    assert row.risk_level == "high"
    assert "BLOCK_ON_SECRET" in row.rules_applied


# ---------------------------------------------------------------------------
# redact path (PII)
# ---------------------------------------------------------------------------

def test_single_pii_creates_allow_audit_row_with_alert(auth_headers):
    """
    Step 21A: a prompt with ONE email -> allow + alert; audit row has
    action='allow', alert_emitted=True, reason='single_pii_detected'.
    """
    headers = {"X-API-Key": auth_headers["X-API-Key"]}
    client_id = auth_headers["client_id"]

    response = client.post(
        "/api/chat",
        json={"prompt": "Email me at john.doe@example.com please"},
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "allow"
    assert data["alert_emitted"] is True

    row = _latest_audit_for(client_id)
    assert row is not None
    assert row.action == "allow"
    assert row.alert_emitted is True
    assert "ALLOW_WITH_ALERT_ON_SINGLE_PII" in row.rules_applied


# ---------------------------------------------------------------------------
# response-leak path (502)
# ---------------------------------------------------------------------------

def test_response_leak_creates_audit_row(monkeypatch, auth_headers):
    """If the response leaks a secret -> 502 AND audit row for response-leak."""
    from app.api import chat as chat_module
    from app.providers.base import ProviderResponse

    def _leaking_provider(prompt: str) -> ProviderResponse:
        return ProviderResponse(
            content="Leaked: sk-" + "z" * 30,
            provider="mock",
            model="mock-leak-test",
            finish_reason="stop",
        )

    monkeypatch.setattr(chat_module, "call_mock_provider", _leaking_provider)

    headers = {"X-API-Key": auth_headers["X-API-Key"]}
    client_id = auth_headers["client_id"]

    response = client.post(
        "/api/chat",
        json={"prompt": "Tell me something safe"},
        headers=headers,
    )
    assert response.status_code == 502

    row = _latest_audit_for(client_id)
    assert row is not None
    assert row.action == "block"
    assert row.reason == "response_leak_detected"


# ---------------------------------------------------------------------------
# PRIVACY: raw prompt must NOT appear in audit row
# ---------------------------------------------------------------------------

def test_raw_prompt_text_is_not_stored_in_audit(auth_headers):
    """
    Paper §12: metadata-only audit records — no raw prompt stored.

    We send a very distinctive prompt and verify it does NOT appear in
    any column of the audit row.
    """
    distinctive_prompt = "MY_UNIQUE_PROMPT_MARKER_XYZ_12345 what's the capital of France?"
    headers = {"X-API-Key": auth_headers["X-API-Key"]}
    client_id = auth_headers["client_id"]

    response = client.post(
        "/api/chat",
        json={"prompt": distinctive_prompt},
        headers=headers,
    )
    assert response.status_code == 200

    row = _latest_audit_for(client_id)
    assert row is not None

    # Check every text-like column does not contain the raw prompt marker
    for attr in ("reason", "rules_applied", "client_id", "model"):
        value = getattr(row, attr, None)
        if value is not None:
            assert "MY_UNIQUE_PROMPT_MARKER_XYZ_12345" not in str(value), (
                f"Raw prompt leaked into audit column '{attr}'"
            )