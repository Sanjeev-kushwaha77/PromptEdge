"""
Tests: /api/clients endpoints — admin-only client management.

Maps to paper §5.1: "gateway-issued API keys".
"""

import pytest
from fastapi.testclient import TestClient

from app.authentication.security import hash_password
from app.database.database import SessionLocal
from app.database.models import Client, User
from app.main import app

client = TestClient(app)


@pytest.fixture
def admin_token():
    """Create a temporary admin user, log in, return JWT."""
    username = "pytest-admin"
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        admin = User(
            username=username,
            password_hash=hash_password("adminpass123"),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()

    login = client.post(
        "/api/auth/login",
        json={"username": username, "password": "adminpass123"},
    )
    token = login.json()["access_token"]
    yield token

    # Cleanup
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture
def analyst_token():
    """Create a temporary analyst user, log in, return JWT."""
    username = "pytest-analyst"
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        analyst = User(
            username=username,
            password_hash=hash_password("analystpass123"),
            role="analyst",
            is_active=True,
        )
        db.add(analyst)
        db.commit()
    finally:
        db.close()

    login = client.post(
        "/api/auth/login",
        json={"username": username, "password": "analystpass123"},
    )
    token = login.json()["access_token"]
    yield token

    db = SessionLocal()
    try:
        db.query(User).filter(User.username == username).delete()
        db.commit()
    finally:
        db.close()


def test_admin_can_create_client(admin_token):
    """Admin creates a client and gets an API key once."""
    client_id = "pytest-created-client"
    # Cleanup leftover
    db = SessionLocal()
    try:
        db.query(Client).filter(Client.client_id == client_id).delete()
        db.commit()
    finally:
        db.close()

    response = client.post(
        "/api/clients",
        json={
            "client_id": client_id,
            "name": "Pytest Created Client",
            "allowed_models": "*",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["client_id"] == client_id
    assert data["api_key"].startswith("pe_")  # our prefix

    # Cleanup
    db = SessionLocal()
    try:
        db.query(Client).filter(Client.client_id == client_id).delete()
        db.commit()
    finally:
        db.close()


def test_analyst_cannot_create_client(analyst_token):
    """Analyst gets 403 when trying to create a client."""
    response = client.post(
        "/api/clients",
        json={"client_id": "x", "name": "nope", "allowed_models": "*"},
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 403


def test_admin_can_list_clients(admin_token):
    """Admin can list clients (no raw keys)."""
    response = client.get(
        "/api/clients",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    clients = response.json()
    assert isinstance(clients, list)


def test_client_listing_does_not_include_api_keys(admin_token):
    """Response from GET /api/clients must never include api_key."""
    response = client.get(
        "/api/clients",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    for c in response.json():
        assert "api_key" not in c