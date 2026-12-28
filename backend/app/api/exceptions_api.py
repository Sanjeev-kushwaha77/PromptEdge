"""
PromptEdge — Policy Exceptions API (Admin)

Endpoints:
  GET    /api/exceptions       -> list active exceptions (admin)
  POST   /api/exceptions       -> create a scoped exception (admin)
  DELETE /api/exceptions/{id}  -> revoke an exception (admin)
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.authentication.dependencies import require_admin
from app.database.database import get_db
from app.database.models import PolicyException, User
from app.security.exceptions import (
    create_exception,
    list_active_exceptions,
    revoke_exception,
)

router = APIRouter(prefix="/api/exceptions", tags=["exceptions"])


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class ExceptionResponse(BaseModel):
    id: int
    client_id: str
    rule_id: str
    reason: Optional[str]
    created_by: Optional[str]
    expires_at: str
    is_active: bool


class ExceptionCreateRequest(BaseModel):
    client_id: str
    rule_id: str
    reason: Optional[str] = None
    days: int = 7


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------

@router.get("", response_model=list[ExceptionResponse])
def list_exceptions(
    client_id: Optional[str] = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """List all active (non-expired) exceptions, optionally filtered by client."""
    rows = list_active_exceptions(db, client_id=client_id)
    return [
        ExceptionResponse(
            id=r.id,
            client_id=r.client_id,
            rule_id=r.rule_id,
            reason=r.reason,
            created_by=r.created_by,
            expires_at=r.expires_at.isoformat() if r.expires_at else "",
            is_active=r.is_active,
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

@router.post("", response_model=ExceptionResponse, status_code=status.HTTP_201_CREATED)
def create_exc(
    request: ExceptionCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create a scoped exception for a specific client + rule."""
    from app.security.policy_engine import _EXCEPTABLE_RULES

    if request.rule_id not in _EXCEPTABLE_RULES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Rule '{request.rule_id}' is not exception-able",
        )

    exc = create_exception(
        db,
        client_id=request.client_id,
        rule_id=request.rule_id,
        reason=request.reason,
        created_by=admin.username,
        days=request.days,
    )
    return ExceptionResponse(
        id=exc.id,
        client_id=exc.client_id,
        rule_id=exc.rule_id,
        reason=exc.reason,
        created_by=exc.created_by,
        expires_at=exc.expires_at.isoformat(),
        is_active=exc.is_active,
    )


# ---------------------------------------------------------------------------
# Revoke
# ---------------------------------------------------------------------------

@router.delete("/{exception_id}")
def delete_exception(
    exception_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Revoke (deactivate) an exception by id."""
    ok = revoke_exception(db, exception_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Exception not found")
    return {"ok": True, "exception_id": exception_id}