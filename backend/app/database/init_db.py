"""
PromptEdge — Database Initialization

Creates all tables defined in models.py.

Usage (from backend/):
    python -m app.database.init_db
"""

from __future__ import annotations

from app.database.database import Base, engine
from app.database import models  # noqa: F401  (import registers models)


def init_db() -> None:
    """Create all tables (idempotent)."""
    Base.metadata.create_all(bind=engine)
    print("Tables created (or already exist).")
    for table_name in Base.metadata.tables:
        print(f"  - {table_name}")


if __name__ == "__main__":
    init_db()