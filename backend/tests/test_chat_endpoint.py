"""
Tests: /api/chat endpoint — end-to-end gateway pipeline.

Verifies the full flow:
    prompt -> inspection -> risk -> policy -> action -> response

Maps to paper claims:
  §9: step-by-step gateway behavior
  §11: policy actions (allow / block / redact)
  §3.1 Objective 3: enforce security policies
  v2: alert_emitted on medium-risk decisions (FP mitigation)

Note: first test in this file will be ~1-2s slower because Presidio
loads spaCy on first call (singleton after that).
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Allow path
# ---------------------------------------------------------------------------

def test_safe_prompt_is_allowed():
    """A normal business prompt should be allowed with a mock response."""
    response = client.post(
        "/api/chat",
        json={"prompt": "What is the weather in Mumbai tomorrow?"},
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

def test_secret_prompt_is_blocked():
    """A prompt containing an API key should be blocked with 403."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Use this key: sk-" + "a" * 30},
    )

    assert response.status_code == 403
    detail = response.json()["detail"]
    assert detail["action"] == "block"
    assert detail["risk_level"] == "high"
    assert "BLOCK_ON_SECRET" in detail["rules_applied"]


# ---------------------------------------------------------------------------
# Redact path (PII) + async alert flag
# ---------------------------------------------------------------------------

def test_pii_prompt_is_redacted_and_emits_alert():
    """A prompt with PII should be redacted and flag an async alert."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Contact me at john.doe@example.com please"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["action"] == "redact"
    assert data["alert_emitted"] is True
    assert "REDACT_ON_PII" in data["rules_applied"]
    # The mock response should reflect the redacted text, not the raw email
    assert data["response"] is not None
    assert "john.doe@example.com" not in data["response"]


# ---------------------------------------------------------------------------
# Validation errors
# ---------------------------------------------------------------------------

def test_empty_prompt_returns_422():
    """Empty prompt fails Pydantic validation (min_length=1)."""
    response = client.post("/api/chat", json={"prompt": ""})
    assert response.status_code == 422


def test_too_long_prompt_returns_422():
    """Prompt over 10000 chars fails Pydantic validation (max_length)."""
    response = client.post("/api/chat", json={"prompt": "a" * 10001})
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Response shape
# ---------------------------------------------------------------------------

def test_response_shape_has_required_fields():
    """Allowed response should carry all documented fields."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Hello there"},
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
def test_response_leak_returns_502(monkeypatch):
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
    )

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["action"] == "block"
    assert detail["reason"] == "response_leak_detected"
    assert "BLOCK_ON_SECRET" in detail["rules_applied"]