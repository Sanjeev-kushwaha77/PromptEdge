"""
PromptEdge — Rate Limiting (Step 25)

Per-API-key rate limiting using slowapi (in-memory storage).

Why per-API-key (not per-IP):
  Multiple clients may share an IP (corporate NAT).
  Keying by API key gives each registered client its own quota.

Behaviour:
  - Default: 30 requests per minute per client (configurable via .env)
  - Exceeding → 429 Too Many Requests with Retry-After header
  - Setting RATE_LIMIT_PER_MINUTE=0 disables limiting

Storage: in-memory (per-process). Limits reset on server restart.
  For multi-instance deployments, swap to Redis-backed storage
  (documented as future work).
"""

from __future__ import annotations

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _get_client_key(request: Request) -> str:
    """
    Custom key function — use X-API-Key header if present; else IP.

    /api/chat always has X-API-Key (auth dependency enforces it).
    Using the key ensures each client gets an independent quota.
    """
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return f"apikey:{api_key}"
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(key_func=_get_client_key, default_limits=[])