"""Idempotent persistence for companies and jobs, keyed by (source, source_job_id)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ingestion.company_boards import CompanyEntry
from app.ingestion.hashing import build_dedup_key, content_hash, normalize_title
from app.ingestion.models import NormalizedJob
from app.models import Company, Job
from app.schemas.enums import (
    EmployerType,
    EmploymentType,
    IndustrySource,
    JobStatus,
    Seniority,
    Source,
    WorkMode,
)

UpsertOutcome = Literal["inserted", "changed", "unchanged", "reactivated"]


def get_or_create_company(session: Session, source: Source, entry: CompanyEntry) -> Company:
    company = session.scalar(
        select(Company).where(Company.source == source, Company.source_slug == entry.slug)
    )
    if company is None:
        company = Company(
            source=source,
            source_slug=entry.slug,
            name=entry.name,
            industry_source=IndustrySource.UNKNOWN,
            employer_type=EmployerType.UNKNOWN,
        )
        session.add(company)
        session.flush()
    elif company.name != entry.name:
        company.name = entry.name
    return company


def upsert_job(
    session: Session,
    company: Company,
    source: Source,
    job: NormalizedJob,
    now: datetime,
) -> UpsertOutcome:
    digest = content_hash(job)
    existing = session.scalar(
        select(Job).where(Job.source == source, Job.source_job_id == job.source_job_id)
    )

    if existing is None:
        session.add(
            Job(
                company_id=company.id,
                source=source,
                source_job_id=job.source_job_id,
                source_url=job.source_url,
                apply_url=job.apply_url,
                title=job.title,
                title_normalized=normalize_title(job.title),
                description_text=job.description_text or "",
                description_html=job.description_html,
                location_raw=job.location_raw or "",
                locations=[],
                work_mode=WorkMode.UNKNOWN,
                employment_type=EmploymentType.UNKNOWN,
                seniority=Seniority.UNKNOWN,
                posted_at=job.posted_at,
                first_seen_at=now,
                last_seen_at=now,
                last_changed_at=now,
                status=JobStatus.ACTIVE,
                content_hash=digest,
                dedup_key=build_dedup_key(company.source_slug, job.title, job.location_raw),
            )
        )
        return "inserted"

    was_expired = existing.status == JobStatus.EXPIRED
    content_changed = existing.content_hash != digest
    existing.last_seen_at = now
    if not was_expired and not content_changed:
        return "unchanged"

    existing.source_url = job.source_url
    existing.apply_url = job.apply_url
    existing.title = job.title
    existing.title_normalized = normalize_title(job.title)
    existing.description_text = job.description_text or ""
    existing.description_html = job.description_html
    existing.location_raw = job.location_raw or ""
    existing.posted_at = job.posted_at
    existing.content_hash = digest
    existing.dedup_key = build_dedup_key(company.source_slug, job.title, job.location_raw)
    existing.status = JobStatus.ACTIVE
    existing.extraction_version = 0
    existing.expired_at = None
    existing.last_changed_at = now
    return "reactivated" if was_expired else "changed"


def expire_missing_jobs(
    session: Session,
    company: Company,
    source: Source,
    seen_ids: set[str],
    now: datetime,
) -> int:
    """Expire active jobs of this company that were absent from a complete board fetch.

    The caller must only invoke this after a successful, non-empty fetch.
    """
    expired = session.scalars(
        update(Job)
        .where(
            Job.company_id == company.id,
            Job.source == source,
            Job.status == JobStatus.ACTIVE,
            Job.source_job_id.not_in(list(seen_ids)),
        )
        .values(status=JobStatus.EXPIRED, expired_at=now, last_changed_at=now)
        .returning(Job.id)
    ).all()
    return len(expired)
