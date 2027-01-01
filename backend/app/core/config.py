"""
PromptEdge — Application Configuration

Reads settings from environment variables (loaded from .env).
Uses pydantic-settings for validation and type coercion.

Why this file exists:
- Central place for all config (no hardcoded secrets in code)
- Pydantic validates types (e.g., APP_PORT must be an int)
- Matches paper §7: "Pydantic + pydantic-settings" for validation
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from .env / environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # ignore unknown env vars (safer for dev)
    )

    # ----- Application -----
    app_name: str = "PromptEdge"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # ----- Security / Auth -----
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # ----- Database -----
    database_url: str = "postgresql+psycopg2://promptedge:promptedge@localhost:5432/promptedge"

    # ----- AI Provider -----
    ai_provider: str = "mock"
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # ----- Policy Engine -----
    fail_policy: str = "closed"
    default_risk_threshold: float = 0.7

        # ----- Rate Limiting (Step 25) -----
    rate_limit_per_minute: int = 30   # 0 = disabled

    # ----- Logging -----
    log_level: str = "INFO"
    store_raw_prompts: bool = False

    # ----- Optional SOC -----
    wazuh_enabled: bool = False
    wazuh_host: str = ""
    wazuh_port: int = 1514


# Module-level singleton — import this everywhere
settings = Settings()