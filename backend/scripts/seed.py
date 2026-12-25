"""
PromptEdge — Seed Script

Creates the first admin user + first API client (if not already present).

Usage (from backend/):
    python scripts/seed.py

After running:
- Admin login:  username=admin  password=admin123  (via POST /api/auth/login)
- API client:   client_id=default-client  -> API key printed ONCE here
- Copy the API key and use it as the X-API-Key header on /api/chat

Security note (paper §12):
- In production, this script would NOT run with hardcoded credentials.
- It's a development convenience for initial setup only.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))



from app.authentication.security import (
    generate_api_key,
    hash_api_key,
    hash_password,
)
from app.database.database import SessionLocal
from app.database.models import Client, User


def main() -> None:
    db = SessionLocal()
    try:
        # --- Admin user ---
        admin = db.query(User).filter(User.username == "admin").first()
        if admin:
            print("Admin user 'admin' already exists — skipping creation.")
        else:
            admin = User(
                username="admin",
                password_hash=hash_password("admin123"),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            print("Created admin user: username='admin' password='admin123'")
            print("  -> Log in at POST /api/auth/login to get a JWT.")

        # --- Default client ---
        client = db.query(Client).filter(Client.client_id == "default-client").first()
        if client:
            print("Client 'default-client' already exists — skipping.")
            print("  (API key is not retrievable again; create a new client if lost.)")
        else:
            raw_key = generate_api_key()
            client = Client(
                client_id="default-client",
                name="Default Client",
                api_key_hash=hash_api_key(raw_key),
                allowed_models="*",
                is_active=True,
            )
            db.add(client)
            db.commit()
            print("\nCreated client: client_id='default-client'")
            print(f"API KEY (copy this — shown ONCE):\n  {raw_key}\n")

    finally:
        db.close()


if __name__ == "__main__":
    main()