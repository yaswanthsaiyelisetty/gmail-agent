from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["local", "test", "development", "staging", "production"] = "local"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    docs_enabled: bool = True
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    database_url: str = (
        "postgresql+asyncpg://gmail_support:local-only-password@localhost:5432/gmail_support"
    )
    database_pool_size: int = Field(default=5, ge=1, le=50)
    database_max_overflow: int = Field(default=5, ge=0, le=50)
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "local-development-secret-change-before-production"  # noqa: S105
    access_token_expires_minutes: int = Field(default=60, ge=5, le=60 * 24)
    password_hash_iterations: int = Field(default=310_000, ge=100_000, le=2_000_000)
    token_encryption_secret: str = "local-token-encryption-secret-change-before-production"  # noqa: S105

    web_app_url: str = "http://localhost:3000"
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_oauth_redirect_uri: str = "http://localhost:8000/api/v1/gmail/callback"
    gmail_oauth_scopes: list[str] = Field(
        default_factory=lambda: [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.send",
        ]
    )

    gemini_api_key: str = ""
    gemini_analysis_model: str = "gemini-2.5-flash"
    gemini_draft_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = Field(default=768, ge=128, le=3072)
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    gemini_timeout_seconds: float = Field(default=30.0, ge=5.0, le=120.0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
