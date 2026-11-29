"""Application settings. The only module that reads environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Read the root .env (when run from backend/) and a backend-local .env if present.
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["dev", "test", "prod"] = "dev"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: str
    jwt_secret: SecretStr
    admin_token: SecretStr
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    @field_validator("jwt_secret", "admin_token")
    @classmethod
    def _reject_weak_secrets(cls, value: SecretStr, info: ValidationInfo) -> SecretStr:
        raw = value.get_secret_value()
        if len(raw) < 32:
            raise ValueError(f"{info.field_name} must be at least 32 characters")
        if raw.startswith("change-me"):
            raise ValueError(f"{info.field_name} is still a placeholder; generate a real value")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
