"""
Tests: /api/auth endpoints — login, /me, JWT protection.

Maps to paper §5.1: "client authentication (gateway-issued API keys / JWT)"
"""

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import hash_password
from app.database.database import SessionLocal
from app.database.models import User
from app.main import app

client = TestClient(app)


@pytest.fixture
def test_user():
    """Create a temporary dashboard user for login tests."""
    username = "pytest-login-user"
    db = SessionLocal()
    try:
        # Clean up any leftover from previous runs
        db.query(User).filter(User.username == username).delete()
        user = User(
            username=username,
            password_hash=hash_password("testpass123"),
            role="analyst",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        yield user
    finally:
        db.query(User).filter(User.username == username).delete()
        db.commit()
        db.close()


def test_login_success_returns_jwt(test_user):
    """Valid username/password returns a JWT token."""
    response = client.post(
        "/api/auth/login",
        json={"username": "pytest-login-user", "password": "testpass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["access_token"].startswith("eyJ")  # JWT header


def test_login_wrong_password_returns_401(test_user):
    """Wrong password returns 401."""
    response = client.post(
        "/api/auth/login",
        json={"username": "pytest-login-user", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_unknown_user_returns_401():
    """Unknown username returns 401."""
    response = client.post(
        "/api/auth/login",
        json={"username": "does-not-exist-xyz", "password": "anything"},
    )
    assert response.status_code == 401


def test_me_with_valid_token(test_user):
    """/api/auth/me returns the logged-in user when Bearer token is valid."""
    login = client.post(
        "/api/auth/login",
        json={"username": "pytest-login-user", "password": "testpass123"},
    )
    token = login.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "pytest-login-user"
    assert data["role"] == "analyst"


def test_me_without_token_returns_401():
    """No Authorization header → 401."""
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_with_invalid_token_returns_401():
    """Garbage token → 401."""
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert response.status_code == 401


def test_chat_without_api_key_returns_401():
    """Protected /api/chat rejects requests without X-API-Key."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Hello"},
    )
    assert response.status_code == 401


def test_chat_with_invalid_api_key_returns_401():
    """Protected /api/chat rejects invalid X-API-Key."""
    response = client.post(
        "/api/chat",
        json={"prompt": "Hello"},
        headers={"X-API-Key": "pe_invalid_key_xyz"},
    )
    assert response.status_code == 401