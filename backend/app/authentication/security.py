"""
PromptEdge — Authentication Primitives

Core security utilities:
  - Password hashing & verification (bcrypt via passlib)
  - JWT creation & verification (python-jose)
  - API key generation & SHA-256 hashing (for API clients)

Design (paper §5.1, §12):
- Passwords are stored as bcrypt hashes, never plaintext.
- API keys are shown ONCE on creation; only SHA-256 hash is stored in DB.
- JWT expiry is read from settings.jwt_access_token_expire_minutes.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings


# ---------------------------------------------------------------------------
# Password hashing (bcrypt)
# ---------------------------------------------------------------------------

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Hash a password with bcrypt."""
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return _pwd_context.verify(plain_password, password_hash)


# ---------------------------------------------------------------------------
# JWT (dashboard users)
# ---------------------------------------------------------------------------

def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """
    Create a signed JWT access token.

    `subject` is typically the username.
    `extra_claims` can carry role etc.
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_access_token_expire_minutes
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "exp": expire,
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    """
    Decode and verify a JWT. Returns payload dict, or None if invalid/expired.
    """
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError:
        return None


# ---------------------------------------------------------------------------
# API keys (for gateway clients)
# ---------------------------------------------------------------------------

def generate_api_key() -> str:
    """
    Generate a URL-safe random API key (prefixed for recognizability).
    Example: 'pe_AbCdEf...'
    """
    return f"pe_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    """
    Store only SHA-256 hash of API key in DB (never store raw key).
    Deterministic hash — so we can look up a client by hashing the
    presented key and querying clients.api_key_hash.
    """
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()