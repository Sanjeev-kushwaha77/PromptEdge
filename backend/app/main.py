"""
PromptEdge — Enterprise AI Security Gateway
FastAPI application entry point.

Rate limiting: in-memory middleware, per API key (30/min default).
"""

import time as _time
from collections import defaultdict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.clients import router as clients_router
from app.api.events import router as events_router
from app.api.exceptions_api import router as exceptions_router
from app.api.stats import router as stats_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Privacy-preserving centralized AI security gateway",
    version="0.1.0",
    debug=settings.app_debug,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Rate limiting middleware — per API key, in-memory sliding window
# ---------------------------------------------------------------------------

_rate_buckets: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Enforce per-API-key rate limit on /api/chat."""
    if request.url.path == "/api/chat" and request.method == "POST":
        if settings.rate_limit_per_minute > 0:
            api_key = request.headers.get("X-API-Key", "")
            if api_key:
                now = _time.time()
                window_start = now - 60
                bucket = [t for t in _rate_buckets[api_key] if t > window_start]
                if len(bucket) >= settings.rate_limit_per_minute:
                    return JSONResponse(
                        status_code=429,
                        content={
                            "detail": f"Rate limit exceeded: {settings.rate_limit_per_minute} requests/minute",
                        },
                        headers={"Retry-After": "60"},
                    )
                bucket.append(now)
                _rate_buckets[api_key] = bucket
    return await call_next(request)


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(chat_router)
app.include_router(auth_router)
app.include_router(clients_router)
app.include_router(events_router)
app.include_router(exceptions_router)
app.include_router(stats_router)


@app.get("/health")
def health_check() -> dict:
    """Health endpoint for monitoring / load balancer checks."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "version": "0.1.0",
    }