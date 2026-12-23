"""
Test: /health endpoint

Verifies the FastAPI app starts and the health route responds correctly.
This is test #1 for the PromptEdge project (paper §7: Pytest).
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200():
    """Health endpoint should return HTTP 200."""
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_expected_fields():
    """Health response should include status, service, environment, version."""
    response = client.get("/health")
    data = response.json()

    assert data["status"] == "ok"
    assert data["service"] == "PromptEdge"
    assert "environment" in data
    assert "version" in data