"""
PromptEdge — Enterprise AI Security Gateway
FastAPI application entry point.

Run (from backend/):
    uvicorn app.main:app --reload

Docs:
    http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

# CORS — allow the React dev server (localhost:5173) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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