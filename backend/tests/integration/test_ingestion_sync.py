from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import create_session_factory
from app.ingestion.company_boards import CompanyEntry
from app.ingestion.errors import BoardNotFoundError
from app.ingestion.models import NormalizedJob
from app.ingestion.service import CompanyResult, FetchBoard, sync_company
from app.models import Job
from app.schemas.enums import JobStatus, Source

ENTRY = CompanyEntry(slug="example-co", name="Example Co")
T0 = datetime(2025, 1, 1, tzinfo=UTC)
HOUR = timedelta(hours=1)


def _job(job_id: str, title: str = "Engineer") -> NormalizedJob:
    return NormalizedJob(
        source_job_id=job_id,
        source_url=f"https://example.test/jobs/{job_id}",
        apply_url=f"https://example.test/jobs/{job_id}/apply",
        title=title,
        description_html="<p>Build things</p>",
        description_text="Build things",
        location_raw="Remote",
        posted_at=None,
    )


def _both(_slug: str) -> list[NormalizedJob]:
    return [_job("1"), _job("2")]


def _only_one(_slug: str) -> list[NormalizedJob]:
    return [_job("1")]


def _missing(_slug: str) -> list[NormalizedJob]:
    raise BoardNotFoundError("board returned 404")


def _empty(_slug: str) -> list[NormalizedJob]:
    return []


def _sync(factory: sessionmaker[Session], fetch: FetchBoard, when: datetime) -> CompanyResult:
    return sync_company(factory, Source.GREENHOUSE, ENTRY, fetch, when)


def _statuses(engine: Engine) -> dict[str, JobStatus]:
    with Session(engine) as session:
        rows = session.execute(select(Job.source_job_id, Job.status)).all()
        return {row.source_job_id: row.status for row in rows}


def test_expiry_lifecycle(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)

    first = _sync(factory, _both, T0)
    assert first.inserted == 2
    assert first.error is None
    assert _statuses(migrated_db) == {"1": JobStatus.ACTIVE, "2": JobStatus.ACTIVE}

    second = _sync(factory, _only_one, T0 + HOUR)
    assert second.expired == 1
    assert _statuses(migrated_db) == {"1": JobStatus.ACTIVE, "2": JobStatus.EXPIRED}

    failed = _sync(factory, _missing, T0 + 2 * HOUR)
    assert failed.error is not None
    assert _statuses(migrated_db) == {"1": JobStatus.ACTIVE, "2": JobStatus.EXPIRED}

    empty = _sync(factory, _empty, T0 + 3 * HOUR)
    assert empty.expired == 0
    assert _statuses(migrated_db) == {"1": JobStatus.ACTIVE, "2": JobStatus.EXPIRED}

    back = _sync(factory, _both, T0 + 4 * HOUR)
    assert back.reactivated == 1
    assert _statuses(migrated_db) == {"1": JobStatus.ACTIVE, "2": JobStatus.ACTIVE}


def test_rerun_is_idempotent_and_detects_title_change(migrated_db: Engine) -> None:
    factory = create_session_factory(migrated_db)
    _sync(factory, _both, T0)

    again = _sync(factory, _both, T0 + HOUR)
    assert (again.inserted, again.changed, again.unchanged) == (0, 0, 2)

    def _retitled(_slug: str) -> list[NormalizedJob]:
        return [_job("1", title="Senior Engineer"), _job("2")]

    changed = _sync(factory, _retitled, T0 + 2 * HOUR)
    assert changed.changed == 1
    assert changed.unchanged == 1
