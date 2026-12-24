"""
PromptEdge — Database Engine & Session

Creates the SQLAlchemy engine from settings.database_url and provides
a session factory.

Design:
- Engine is created once at import time (pooled connections)
- get_db() is a FastAPI dependency that yields a session per request
- No raw SQL — all access goes through ORM models
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


# ---------------------------------------------------------------------------
# Engine + session factory
# ---------------------------------------------------------------------------

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,   # check connection is alive before using it
    echo=False,           # set True to log SQL during debugging
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


# ---------------------------------------------------------------------------
# Base class for all ORM models
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


# ---------------------------------------------------------------------------
# FastAPI dependency — yields a session per request, closes when done
# ---------------------------------------------------------------------------

def get_db():
    """
    FastAPI dependency: yields a DB session and ensures it closes.

    Usage in route:
        def endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()