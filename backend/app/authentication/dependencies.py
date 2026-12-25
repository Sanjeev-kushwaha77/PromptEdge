"""
PromptEdge — FastAPI Auth Dependencies

Provides reusable FastAPI dependencies:
  - get_current_user   : validates JWT -> returns User
  - require_admin      : ensures User.role == "admin" (or 403)
  - get_current_client : validates X-API-Key -> returns Client (for /api/chat)

All dependencies raise 401/403 HTTPExceptions on failure.
"""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.authentication.security import decode_access_token, hash_api_key
from app.database.database import get_db
from app.database.models import Client, User


# ---------------------------------------------------------------------------
# Dashboard user (JWT)
# ---------------------------------------------------------------------------

def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """
    Read 'Authorization: Bearer <token>' header, validate JWT, return User.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not authorization or not authorization.lower().startswith("bearer "):
        raise credentials_exception

    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise credentials_exception

    username = payload["sub"]
    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active:
        raise credentials_exception

    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Ensure the current user has role 'admin', else 403."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user


# ---------------------------------------------------------------------------
# API client (API key)
# ---------------------------------------------------------------------------

def get_current_client(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> Client:
    """
    Read 'X-API-Key' header, look up hashed key in clients table, return Client.
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
        )

    key_hash = hash_api_key(x_api_key)
    client = db.query(Client).filter(Client.api_key_hash == key_hash).first()
    if client is None or not client.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key",
        )

    return client