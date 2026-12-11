import os
from functools import lru_cache
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Placement Intelligence"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-insecure-change-me-in-production-min-32-chars"
    ENCRYPTION_KEY: str = ""
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    DATABASE_URL: str = "sqlite:///./placement_dev.db"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_ALWAYS_EAGER: bool = True

    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_BOT_USERNAME: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/integrations/gmail/callback"

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@placementdemo.com"
    SMTP_USE_TLS: bool = True

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120
    DEMO_SEED_ON_STARTUP: bool = True
    ENABLE_IN_APP_REMINDER_LOOP: bool = False

    @model_validator(mode="after")
    def _apply_vercel_defaults(self) -> "Settings":
        vercel_host = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or os.environ.get("VERCEL_URL")
        if vercel_host:
            origin = f"https://{vercel_host}"
            if self.FRONTEND_URL == "http://localhost:5173":
                self.FRONTEND_URL = origin
            if self.BACKEND_URL == "http://localhost:8000":
                self.BACKEND_URL = origin
            if self.GOOGLE_REDIRECT_URI == "http://localhost:8000/api/integrations/gmail/callback":
                self.GOOGLE_REDIRECT_URI = f"{origin}/api/integrations/gmail/callback"
            if origin not in self.CORS_ORIGINS:
                self.CORS_ORIGINS = f"{self.CORS_ORIGINS},{origin}"
        return self

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def has_anthropic_key(self) -> bool:
        key = (self.ANTHROPIC_API_KEY or "").strip()
        return bool(key) and not key.startswith("your-") and not key.startswith("sk-ant-placeholder")

    @property
    def has_telegram_bot(self) -> bool:
        return bool((self.TELEGRAM_BOT_TOKEN or "").strip())

    @property
    def has_google_oauth(self) -> bool:
        return bool((self.GOOGLE_CLIENT_ID or "").strip() and (self.GOOGLE_CLIENT_SECRET or "").strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
