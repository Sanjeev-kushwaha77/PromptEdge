
"""
PromptEdge — Clients API (Admin only)

Endpoints:
  POST  /api/clients              -> create a new API client, return raw API key ONCE
  GET   /api/clients              -> list clients (no raw keys, only metadata)
  PATCH /api/clients/{client_id}/toggle -> activate or deactivate a client
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.authentication.dependencies import require_admin
from app.authentication.security import generate_api_key, hash_api_key
from app.database.database import get_db
from app.database.models import Client, User

router = APIRouter(prefix="/api/clients", tags=["clients"])


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class ClientCreateRequest(BaseModel):
    client_id: str
    name: str
    allowed_models: str = "*"


class ClientCreatedResponse(BaseModel):
    client_id: str
    name: str
    allowed_models: str
    api_key: str  # shown ONCE — store it now, cannot retrieve later


class ClientResponse(BaseModel):
    id: int
    client_id: str
    name: str
    allowed_models: str
    is_active: bool


class ClientToggleRequest(BaseModel):
    is_active: bool


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("", response_model=ClientCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_client(
    request: ClientCreateRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Create a new API client and return its raw API key ONCE."""
    existing = db.query(Client).filter(Client.client_id == request.client_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Client '{request.client_id}' already exists",
        )

    raw_key = generate_api_key()
    client = Client(
        client_id=request.client_id,
        name=request.name,
        api_key_hash=hash_api_key(raw_key),
        allowed_models=request.allowed_models,
        is_active=True,
    )
    db.add(client)
    db.commit()
    db.refresh(client)

    return ClientCreatedResponse(
        client_id=client.client_id,
        name=client.name,
        allowed_models=client.allowed_models,
        api_key=raw_key,
    )


@router.get("", response_model=list[ClientResponse])
def list_clients(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """List all registered clients (metadata only — never the API key)."""
    clients = db.query(Client).order_by(Client.id).all()
    return [
        ClientResponse(
            id=c.id,
            client_id=c.client_id,
            name=c.name,
            allowed_models=c.allowed_models,
            is_active=c.is_active,
        )
        for c in clients
    ]


@router.patch("/{client_id}/toggle", response_model=ClientResponse)
def toggle_client(
    client_id: str,
    request: ClientToggleRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """
    Activate or deactivate a client without deleting it.

    - Deactivated clients → 401 on /api/chat (existing API key rejected)
    - Re-activated → same API key works again (hash still in DB)
    - Record preserved — audit trail stays intact
    """
    c = db.query(Client).filter(Client.client_id == client_id).first()
    if c is None:
        raise HTTPException(status_code=404, detail="Client not found")

    c.is_active = request.is_active
    db.commit()
    db.refresh(c)

    return ClientResponse(
        id=c.id,
        client_id=c.client_id,
        name=c.name,
        allowed_models=c.allowed_models,
        is_active=c.is_active,
    )
