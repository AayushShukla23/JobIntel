from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import Engine, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db import create_session_factory
from app.extraction import service as extraction_service
from app.extraction.extractor import extract_job as real_extract
from app.extraction.service import run_extraction
from app.extraction.types import ExtractionResult, JobText
from app.ingestion.company_boards import CompanyEntry
from app.ingestion.models import NormalizedJob
from app.ingestion.service import sync_company
from app.models import Job
from app.schemas.enums import SalaryPeriod, Seniority, Source, WorkMode

T0 = datetime(2025, 1, 1, tzinfo=UTC)
ENTRY = CompanyEntry(slug="extract-co", name="Extract Co")
JOB_A_TEXT = "Pay: $120k–$150k per year. Requires 3+ years of experience."  # noqa: RUF001


def _posting(
    job_id: str, title: str, location: str | None, description: str | None
) -> NormalizedJob:
    return NormalizedJob(
        source_job_id=job_id,
        source_url=f"https://example.test/jobs/{job_id}",
        apply_url=f"https://example.test/jobs/{job_id}/apply",
        title=title,
        description_html=None,
        description_text=description,
        location_raw=location,
        posted_at=None,
    )


def _seed(factory: sessionmaker[Session], description_a: str = JOB_A_TEXT) -> None:
    def fetch(_slug: str) -> list[NormalizedJob]:
        return [
            _posting("a", "Senior Backend Engineer", "Remote, US", description_a),
            _posting(
                "b",
                "Engineering Intern",
                "New York, NY",
                "Competitive salary. We have 10 years of experience.",
            ),
        ]

    sync_company(factory, Source.GREENHOUSE, ENTRY, fetch, T0)


def _rows_by_id(engine: Engine) -> dict[str, Job]:
    with Session(engine) as session:
        return {job.source_job_id: job for job in session.scalars(select(Job)).all()}


def test_extraction_writes_evidence_and_is_idempotent(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)
    _seed(factory)

    first = run_extraction(factory)
    assert (first.selected, first.written, first.failed) == (2, 2, 0)

    rows = _rows_by_id(migrated_db)
    a = rows["a"]
    assert a.work_mode == WorkMode.REMOTE
    assert a.work_mode_evidence == "Remote"
    assert a.seniority == Seniority.SENIOR
    assert a.seniority_evidence == "Senior"
    assert a.salary_min == Decimal("120000")
    assert a.salary_max == Decimal("150000")
    assert a.salary_period == SalaryPeriod.YEAR
    assert a.salary_evidence == "$120k–$150k per year"  # noqa: RUF001
    assert a.min_years_experience == 3
    assert a.experience_evidence == "3+ years of experience"
    assert a.locations == []

    b = rows["b"]
    assert b.work_mode == WorkMode.UNKNOWN
    assert b.work_mode_evidence is None
    assert b.seniority == Seniority.INTERN
    assert b.salary_min is None
    assert b.min_years_experience is None
    assert b.locations == ["New York, NY"]

    second = run_extraction(factory)
    assert (second.selected, second.written) == (0, 0)


def test_every_stored_evidence_string_is_literal(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)
    _seed(factory)
    run_extraction(factory)

    checked = 0
    for job in _rows_by_id(migrated_db).values():
        fields = [job.title, job.location_raw or "", job.description_text or ""]
        for evidence in (
            job.work_mode_evidence,
            job.employment_type_evidence,
            job.seniority_evidence,
            job.salary_evidence,
            job.experience_evidence,
        ):
            if evidence is None:
                continue
            checked += 1
            assert any(evidence in field for field in fields), (job.source_job_id, evidence)
    assert checked >= 4


def test_version_bump_reprocesses_each_job_once(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)
    _seed(factory)
    run_extraction(factory, version=1)

    assert run_extraction(factory, version=2).selected == 2
    assert run_extraction(factory, version=2).selected == 0


def test_changed_description_is_reextracted(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)
    _seed(factory)
    run_extraction(factory)

    _seed(factory, description_a="Pay: $130k–$160k per year. Requires 4+ years of experience.")  # noqa: RUF001
    report = run_extraction(factory)
    assert report.selected == 1

    a = _rows_by_id(migrated_db)["a"]
    assert a.salary_min == Decimal("130000")
    assert a.min_years_experience == 4


def test_one_failing_job_does_not_stop_the_run(
    migrated_db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = create_session_factory(migrated_db)
    _seed(factory)

    def flaky(job: JobText) -> ExtractionResult:
        if job.title == "Engineering Intern":
            raise RuntimeError("simulated parser failure")
        return real_extract(job)

    monkeypatch.setattr(extraction_service, "extract_job", flaky)
    report = run_extraction(factory)
    assert (report.selected, report.written, report.failed) == (2, 1, 1)

    rows = _rows_by_id(migrated_db)
    assert rows["a"].extraction_version == 1
    assert rows["b"].extraction_version == 0


def test_database_rejects_category_without_evidence(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)
    _seed(factory)

    with pytest.raises(IntegrityError), Session(migrated_db) as session, session.begin():
        session.execute(
            update(Job)
            .where(Job.source_job_id == "a")
            .values(work_mode=WorkMode.REMOTE, work_mode_evidence=None)
        )
