"""Settings refuse missing or placeholder secrets."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings

DB = "postgresql+psycopg://test:test@localhost:5432/test"
GOOD = "x" * 40


def test_short_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least 32"):
        Settings(_env_file=None, database_url=DB, jwt_secret="short", admin_token=GOOD)


def test_placeholder_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="placeholder"):
        Settings(
            _env_file=None,
            database_url=DB,
            jwt_secret="change-me-generate-a-real-value-please",
            admin_token=GOOD,
        )


def test_valid_settings_load() -> None:
    settings = Settings(_env_file=None, database_url=DB, jwt_secret=GOOD, admin_token=GOOD)
    assert settings.log_level == "INFO"
    assert settings.cors_origins == ["http://localhost:3000"]
