"""Quick manual test: can Python reach the promptedge PostgreSQL database?"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

import psycopg2

from app.core.config import settings

print(f"Connecting to: {settings.database_url}")

raw_url = settings.database_url.replace("postgresql+psycopg2://", "postgresql://")
conn = psycopg2.connect(raw_url)
cur = conn.cursor()
cur.execute("SELECT version();")
version = cur.fetchone()[0]
print(f"Connected! Server: {version[:70]}")
cur.close()
conn.close()