"""Database-level guarantees. These must hold even when application code has a bug."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Company, Job
from app.schemas.enums import SalaryPeriod, Source


def _company(session: Session, slug: str = "acme") -> Company:
    company = Company(source=Source.GREENHOUSE, source_slug=slug, name="Acme Labs")
    session.add(company)
    session.flush()
    return company


def _job(company: Company, **overrides: Any) -> Job:
    fields: dict[str, Any] = {
        "company_id": company.id,
        "source": Source.GREENHOUSE,
        "source_job_id": "1001",
        "source_url": "https://job-boards.greenhouse.io/acme/jobs/1001",
        "title": "Senior Python Engineer",
        "title_normalized": "senior python engineer",
        "description_text": "Build FastAPI services on PostgreSQL with pgvector.",
        "content_hash": "a" * 64,
        "dedup_key": "acme|senior python engineer|remote",
    }
    fields.update(overrides)
    return Job(**fields)


def test_job_is_stored_and_search_vector_is_built_by_trigger(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        job = _job(_company(session))
        session.add(job)
        session.commit()
        job_id = job.id

    with migrated_db.connect() as conn:
        matches = conn.execute(
            text("SELECT search_tsv @@ to_tsquery('english', 'fastapi') FROM jobs WHERE id = :id"),
            {"id": job_id},
        ).scalar_one()
    assert matches is True


def test_same_slug_is_allowed_under_different_sources(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        session.add(Company(source=Source.GREENHOUSE, source_slug="acme", name="Acme"))
        session.add(Company(source=Source.LEVER, source_slug="acme", name="Acme"))
        session.commit()


def test_company_slug_is_unique_per_source(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        session.add(Company(source=Source.GREENHOUSE, source_slug="acme", name="Acme"))
        session.add(Company(source=Source.GREENHOUSE, source_slug="acme", name="Acme Again"))
        with pytest.raises(IntegrityError, match="uq_companies_source_slug"):
            session.commit()


def test_industry_confidence_must_be_between_zero_and_one(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        session.add(
            Company(
                source=Source.LEVER,
                source_slug="globex",
                name="Globex",
                industry_confidence=1.5,
            )
        )
        with pytest.raises(IntegrityError, match="industry_confidence_range"):
            session.commit()


def test_same_source_job_id_is_rejected(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        company = _company(session)
        session.add(_job(company))
        session.add(_job(company))
        with pytest.raises(IntegrityError, match="uq_jobs_source_source_job_id"):
            session.commit()


def test_salary_with_evidence_is_accepted(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        session.add(
            _job(
                _company(session),
                salary_min=Decimal("90000"),
                salary_max=Decimal("110000"),
                salary_currency="USD",
                salary_period=SalaryPeriod.YEAR,
                salary_evidence="$90,000 - $110,000 per year",
            )
        )
        session.commit()


def test_salary_without_evidence_is_rejected(migrated_db: Engine) -> None:
    with Session(migrated_db) as session:
        session.add(_job(_company(session), salary_min=Decimal("90000")))
        with pytest.raises(IntegrityError, match="salary_requires_evidence"):
            session.commit()


def test_job_cannot_be_its_own_canonical(migrated_db: Engine) -> None:
    job_id = uuid.uuid4()
    with Session(migrated_db) as session:
        session.add(_job(_company(session), id=job_id, canonical_job_id=job_id))
        with pytest.raises(IntegrityError, match="not_self_canonical"):
            session.commit()


def test_work_mode_outside_vocabulary_is_rejected_by_database(migrated_db: Engine) -> None:
    """Bypasses the ORM on purpose, so the test checks the database rule itself."""
    with Session(migrated_db) as session:
        job = _job(_company(session))
        session.add(job)
        session.flush()
        with pytest.raises(IntegrityError, match="check constraint"):
            session.execute(
                text("UPDATE jobs SET work_mode = 'foobar' WHERE id = :id"),
                {"id": job.id},
            )
