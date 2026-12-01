"""Integration fixtures: a real Postgres with pgvector, reset before each test that uses it.

TEST_DATABASE_URL must point at a database whose name ends in _test. Its public schema is dropped
and rebuilt, so a URL that points at the development database is refused.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url

from alembic import command
from tests.integration.helpers import alembic_config, reset_schema

TEST_URL_ENV = "TEST_DATABASE_URL"


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get(TEST_URL_ENV, "")
    if not url:
        pytest.skip(f"{TEST_URL_ENV} is not set, so integration tests were not run")
    database_name = make_url(url).database or ""
    if not database_name.endswith("_test"):
        msg = (
            f"{TEST_URL_ENV} must point at a database whose name ends in _test "
            f"(got {database_name!r}). Refusing to reset it."
        )
        raise RuntimeError(msg)
    return url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    eng = create_engine(database_url, pool_pre_ping=True)
    yield eng
    eng.dispose()


@pytest.fixture
def empty_db(engine: Engine) -> Iterator[Engine]:
    reset_schema(engine)
    yield engine
    reset_schema(engine)


@pytest.fixture
def migrated_db(empty_db: Engine, database_url: str) -> Engine:
    command.upgrade(alembic_config(database_url), "head")
    return empty_db
