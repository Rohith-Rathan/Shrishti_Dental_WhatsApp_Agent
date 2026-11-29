"""Typed application settings loaded from environment variables (Constitution VIII)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """All runtime configuration. Secrets are SecretStr and never logged."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_version: str = "1.0.0"

    # LLM
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-haiku-5-5"
    llm_provider: Literal["anthropic", "fake"] = "anthropic"
    llm_classify_timeout_seconds: float = Field(default=3.0, gt=0)
    llm_answer_timeout_seconds: float = Field(default=6.0, gt=0)
    llm_answer_max_retries: int = Field(default=1, ge=0, le=3)
    llm_max_tokens: int = Field(default=2048, ge=256, le=16000)
    llm_effort: Literal["low", "medium", "high"] = "low"
    turn_deadline_seconds: float = Field(default=15.0, gt=0)

    # HTTP
    allowed_origins: str = "http://localhost:5173"
    rate_limit_per_minute: int = Field(default=30, ge=1)
    max_body_bytes: int = 16 * 1024

    # Data
    knowledge_dir: Path = BACKEND_DIR / "data"

    # Sessions
    session_ttl_minutes: int = Field(default=60, ge=1)
    session_max_messages: int = Field(default=30, ge=4)
    session_max_count: int = Field(default=1000, ge=1)
    llm_history_turns: int = Field(default=12, ge=2)

    # Logging
    log_level: str = "INFO"
    log_message_content: bool = False

    @field_validator("knowledge_dir", mode="after")
    @classmethod
    def _resolve_knowledge_dir(cls, value: Path) -> Path:
        return value if value.is_absolute() else (BACKEND_DIR / value).resolve()

    @field_validator("allowed_origins", mode="after")
    @classmethod
    def _validate_origins(cls, value: str) -> str:
        origins = [o.strip().rstrip("/") for o in value.split(",") if o.strip()]
        for origin in origins:
            if "*" in origin:
                raise ValueError(
                    "ALLOWED_ORIGINS must list exact origins; wildcards are not allowed"
                )
            if not origin.startswith(("http://", "https://")):
                raise ValueError(f"Invalid origin {origin!r}: must start with http:// or https://")
        return ",".join(origins)

    @model_validator(mode="after")
    def _production_rules(self) -> Settings:
        if self.app_env == "production":
            if self.llm_provider == "fake":
                raise ValueError("LLM_PROVIDER=fake is not allowed when APP_ENV=production")
            if self.log_message_content:
                raise ValueError("LOG_MESSAGE_CONTENT=true is not allowed when APP_ENV=production")
        return self

    @property
    def allowed_origin_list(self) -> list[str]:
        return [o for o in self.allowed_origins.split(",") if o]

    @property
    def llm_configured(self) -> bool:
        if self.llm_provider == "fake":
            return True
        key = self.anthropic_api_key.get_secret_value() if self.anthropic_api_key else ""
        return bool(key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
