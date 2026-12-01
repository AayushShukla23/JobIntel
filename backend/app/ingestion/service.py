"""Ingestion orchestration: fetch one board, persist it, then apply the expiry rule.

Safety rules, each covered by an integration test:
  1. A failed fetch changes nothing. Jobs are never expired on error.
  2. An empty board does not expire existing jobs. It is logged as a warning.
  3. Expiry runs only after every job in the fetched board has been upserted.
  4. One company failing does not stop the other companies.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime

import structlog
from sqlalchemy.orm import Session, sessionmaker

from app.ingestion.company_boards import CompanyEntry
from app.ingestion.errors import IngestionError
from app.ingestion.models import NormalizedJob
from app.ingestion.persistence import expire_missing_jobs, get_or_create_company, upsert_job
from app.schemas.enums import Source

log = structlog.get_logger(__name__)

FetchBoard = Callable[[str], list[NormalizedJob]]


@dataclass
class CompanyResult:
    slug: str
    fetched: int = 0
    inserted: int = 0
    changed: int = 0
    unchanged: int = 0
    reactivated: int = 0
    expired: int = 0
    error: str | None = None


def sync_company(
    session_factory: sessionmaker[Session],
    source: Source,
    entry: CompanyEntry,
    fetch: FetchBoard,
    now: datetime,
) -> CompanyResult:
    result = CompanyResult(slug=entry.slug)
    try:
        jobs = fetch(entry.slug)
    except IngestionError as exc:
        log.error("ingest_fetch_failed", source=source.value, slug=entry.slug, reason=str(exc))
        result.error = str(exc)
        return result

    result.fetched = len(jobs)
    with session_factory() as session, session.begin():
        company = get_or_create_company(session, source, entry)
        outcomes = [upsert_job(session, company, source, job, now) for job in jobs]
        result.inserted = outcomes.count("inserted")
        result.changed = outcomes.count("changed")
        result.unchanged = outcomes.count("unchanged")
        result.reactivated = outcomes.count("reactivated")

        if jobs:
            seen = {job.source_job_id for job in jobs}
            result.expired = expire_missing_jobs(session, company, source, seen, now)
        else:
            log.warning("ingest_empty_board_skipped_expiry", source=source.value, slug=entry.slug)

    log.info("ingest_company_done", source=source.value, **asdict(result))
    return result


def run_source(
    session_factory: sessionmaker[Session],
    source: Source,
    entries: list[CompanyEntry],
    fetch: FetchBoard,
    now: datetime,
) -> list[CompanyResult]:
    results: list[CompanyResult] = []
    for entry in entries:
        try:
            results.append(sync_company(session_factory, source, entry, fetch, now))
        except Exception as exc:
            log.exception("ingest_company_crashed", source=source.value, slug=entry.slug)
            results.append(CompanyResult(slug=entry.slug, error=f"{type(exc).__name__}: {exc}"))
    return results
