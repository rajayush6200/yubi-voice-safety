"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Yubi Voice Safety & Invariant Verification"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    # Security
    secret_key: str = Field(
        default="dev-only-change-in-production-yubi-voice-safety-2026"
    )
    access_token_expire_minutes: int = 60
    algorithm: str = "HS256"
    cors_origins: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"]
    )
    auth_enabled: bool = False
    seed_admin_password: str = ""
    seed_auditor_password: str = ""
    seed_viewer_password: str = ""

    # Rate Limiting
    rate_limit_ingest: str = "120/minute"
    rate_limit_default: str = "300/minute"

    # Database
    database_url: str = "sqlite:///./yubi_safety.db"

    # Async Queue / Workers
    use_celery: bool = False
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    worker_concurrency: int = 4
    max_retry_attempts: int = 3
    queue_max_size: int = 10000

    # Policy & Evaluation
    policy_dir: str = "backend/app/policies/definitions"
    enable_llm_evaluator: bool = False
    llm_provider: str = "none"
    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 10

    # Limits
    max_transcript_turns: int = 500
    max_turn_text_length: int = 10000
    max_batch_size: int = 500
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
