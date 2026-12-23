"""
PromptEdge — Enterprise AI Security Gateway
FastAPI application entry point.

Run (from backend/):
    uvicorn app.main:app --reload

Docs:
    http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Privacy-preserving centralized AI security gateway",
    version="0.1.0",
    debug=settings.app_debug,
)

# Include the chat router (POST /api/chat)
app.include_router(chat_router)


@app.get("/health")
def health_check() -> dict:
    """Health endpoint for monitoring / load balancer checks."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "version": "0.1.0",
    }