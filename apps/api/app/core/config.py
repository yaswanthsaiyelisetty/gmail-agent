import json
from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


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
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )
    cors_origin_regex: str | None = None

    database_url: str = (
        "postgresql+asyncpg://gmail_support:local-only-password@localhost:5432/gmail_support"
    )
    database_pool_size: int = Field(default=5, ge=1, le=50)
    database_max_overflow: int = Field(default=5, ge=0, le=50)
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "local-development-secret-change-before-production"  # noqa: S105
    access_token_expires_minutes: int = Field(default=60, ge=5, le=60 * 24)
    password_hash_iterations: int = Field(default=310_000, ge=100_000, le=2_000_000)
    password_reset_expires_minutes: int = Field(default=30, ge=5, le=24 * 60)
    password_reset_debug_links_enabled: bool = False
    token_encryption_secret: str = "local-token-encryption-secret-change-before-production"  # noqa: S105

    web_app_url: str = "http://localhost:3000"
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_oauth_redirect_uri: str = "http://localhost:8000/api/v1/gmail/callback"
    gmail_oauth_scopes: Annotated[list[str], NoDecode] = Field(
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

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if not isinstance(value, str):
            return value

        stripped = value.strip()
        if stripped.startswith("postgres://"):
            stripped = f"postgresql+asyncpg://{stripped.removeprefix('postgres://')}"
        if stripped.startswith("postgresql://"):
            stripped = f"postgresql+asyncpg://{stripped.removeprefix('postgresql://')}"

        parsed = urlsplit(stripped)
        query_params: list[tuple[str, str]] = []
        for key, param_value in parse_qsl(parsed.query, keep_blank_values=True):
            if key == "channel_binding":
                continue
            if key == "sslmode":
                if param_value and param_value.lower() not in {"disable", "allow"}:
                    query_params.append(("ssl", "require"))
                continue
            query_params.append((key, param_value))

        query = urlencode(query_params)
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, parsed.fragment))

    @field_validator("cors_origins", "gmail_oauth_scopes", mode="before")
    @classmethod
    def parse_string_list(cls, value: list[str] | str) -> list[str]:
        if isinstance(value, list):
            return value
        if not isinstance(value, str):
            return []

        stripped = value.strip()
        if not stripped:
            return []

        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            pass

        return [
            item.strip().strip('"').strip("'")
            for item in stripped.split(",")
            if item.strip().strip('"').strip("'")
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
