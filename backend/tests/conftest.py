"""Shared fixtures. Tests build settings explicitly and never read a developer's .env."""

from __future__ import annotations

import pytest

from app.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        database_url="postgresql+psycopg://test:test@localhost:5432/test",
        jwt_secret="test-jwt-secret-0123456789abcdef0123456789",
        admin_token="test-admin-token-0123456789abcdef0123",
        cors_origins=["http://localhost:3000"],
    )
