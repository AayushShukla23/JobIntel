"""Migrations apply from empty, reverse cleanly, and match the ORM models."""

from __future__ import annotations

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

import app.models  # noqa: F401  # registers every model on Base.metadata
from alembic import command
from app.db import Base
from tests.integration.helpers import alembic_config

EXPECTED_TABLES = {"companies", "jobs"}
EXPECTED_EXTENSIONS = {"vector", "pg_trgm", "pgcrypto"}


def _tables(engine: Engine) -> set[str]:
    return set(inspect(engine).get_table_names())


def test_upgrade_from_empty_creates_tables(empty_db: Engine, database_url: str) -> None:
    command.upgrade(alembic_config(database_url), "head")
    assert _tables(empty_db) >= EXPECTED_TABLES


def test_extensions_are_installed(migrated_db: Engine) -> None:
    with migrated_db.connect() as conn:
        installed = set(conn.execute(text("SELECT extname FROM pg_extension")).scalars())
    assert installed >= EXPECTED_EXTENSIONS


def test_downgrade_to_base_removes_tables_and_upgrade_restores_them(
    migrated_db: Engine, database_url: str
) -> None:
    cfg = alembic_config(database_url)
    command.downgrade(cfg, "base")
    assert not (EXPECTED_TABLES & _tables(migrated_db))
    command.upgrade(cfg, "head")
    assert _tables(migrated_db) >= EXPECTED_TABLES


def test_models_match_migrated_schema(migrated_db: Engine) -> None:
    """Fails if a model changed without a migration. Same check as `alembic check`."""
    with migrated_db.connect() as conn:
        context = MigrationContext.configure(conn, opts={"compare_type": True})
        differences = compare_metadata(context, Base.metadata)
    assert differences == []
