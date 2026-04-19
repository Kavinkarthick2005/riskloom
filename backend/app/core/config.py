"""
RiskLoom – Application Settings
Reads configuration from environment variables / .env file using pydantic-settings.
"""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import AnyUrl, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object for the entire RiskLoom backend.

    All values are read from environment variables (case-insensitive).
    A `.env` file in the current working directory is automatically loaded.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",          # silently ignore unrecognised env vars
    )

    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = "RiskLoom"
    APP_VERSION: str = "1.0"
    DEBUG: bool = False

    # ── Database ─────────────────────────────────────────────────────────────
    DATABASE_URL: str = Field(
        ...,
        description="Async-compatible PostgreSQL DSN, e.g. postgresql+asyncpg://user:pass@host/db",
    )

    # ── Redis ────────────────────────────────────────────────────────────────
    REDIS_URL: str = Field(
        ...,
        description="Redis connection URL, e.g. redis://redis:6379/0",
    )

    # ── Celery / RabbitMQ ────────────────────────────────────────────────────
    CELERY_BROKER_URL: str = Field(
        ...,
        description="Celery broker URL, e.g. amqp://guest:guest@rabbitmq:5672//",
    )
    CELERY_RESULT_BACKEND: str | None = None  # falls back to REDIS_URL at runtime

    # ── Market Data ───────────────────────────────────────────────────────────
    ALPHA_VANTAGE_API_KEY: str = Field(
        ...,
        description="Alpha Vantage API key for real market price feeds",
    )
    MOCK_MARKET_DATA: bool = Field(
        default=True,
        description="When True, yfinance is used instead of Alpha Vantage (no quota)",
    )

    # ── Firebase Auth ─────────────────────────────────────────────────────────
    FIREBASE_PROJECT_ID: str = Field(..., description="Firebase GCP project id")
    FIREBASE_CLIENT_EMAIL: str = Field(..., description="Firebase service-account email")
    FIREBASE_PRIVATE_KEY: str = Field(
        ...,
        description="PEM private key (\\n-escaped) for the Firebase service account",
    )

    # ── SendGrid ──────────────────────────────────────────────────────────────
    SENDGRID_API_KEY: str = Field(..., description="SendGrid API key for email delivery")
    SENDGRID_FROM_EMAIL: str = "noreply@riskloom.io"

    # ── Groq AI ───────────────────────────────────────────────────────────────
    GROQ_API_KEY: str = Field(..., description="Groq cloud API key for LLM features")
    GROQ_MODEL: str = "llama3-70b-8192"

    # ── Risk Engine ───────────────────────────────────────────────────────────
    RISK_FREE_RATE: float = Field(
        default=0.065,
        ge=0.0,
        le=1.0,
        description="Annual risk-free rate used in Sharpe / Sortino calculations (0–1)",
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = [
        "http://localhost",
        "http://localhost:3000",
    ]

    # ── Validators ────────────────────────────────────────────────────────────
    @field_validator("FIREBASE_PRIVATE_KEY", mode="before")
    @classmethod
    def _unescape_private_key(cls, v: str) -> str:
        """Replace literal \\n sequences with real newlines in the PEM block."""
        return v.replace("\\n", "\n")

    @model_validator(mode="after")
    def _set_celery_result_backend(self) -> "Settings":
        """Default the Celery result backend to the Redis URL if not explicitly set."""
        if self.CELERY_RESULT_BACKEND is None:
            self.CELERY_RESULT_BACKEND = self.REDIS_URL
        return self

    # ── Convenience helpers ───────────────────────────────────────────────────
    @property
    def firebase_credentials_dict(self) -> dict:
        """Return a dict suitable for firebase_admin.credentials.Certificate()."""
        return {
            "type": "service_account",
            "project_id": self.FIREBASE_PROJECT_ID,
            "private_key": self.FIREBASE_PRIVATE_KEY,
            "client_email": self.FIREBASE_CLIENT_EMAIL,
            "token_uri": "https://oauth2.googleapis.com/token",
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton of the Settings object."""
    return Settings()


# Module-level singleton – import this in the rest of the codebase
settings: Settings = get_settings()
