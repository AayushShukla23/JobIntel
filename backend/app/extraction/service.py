"""Run rule-based extraction over stored active jobs.

Each job is read, extracted, and written in its own transaction, so a job is either fully
updated to the current version or left untouched. A failing job is logged and skipped. The
run continues, and the job is retried on the next run.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

import structlog
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.extraction.extractor import extract_job
from app.extraction.types import ExtractionResult, JobText
from app.models import Job
from app.schemas.enums import (
    EmploymentType,
    JobStatus,
    SalaryPeriod,
    Seniority,
    WorkMode,
)

log = structlog.get_logger(__name__)

EXTRACTION_VERSION: int = 1


@dataclass
class ExtractionReport:
    selected: int = 0
    written: int = 0
    failed: int = 0
    failed_job_ids: list[str] = field(default_factory=list)


def _pending_ids(session: Session, version: int, limit: int | None) -> list[uuid.UUID]:
    statement = (
        select(Job.id)
        .where(
            Job.status == JobStatus.ACTIVE,
            or_(Job.extraction_version.is_(None), Job.extraction_version != version),
        )
        .order_by(Job.first_seen_at, Job.id)
    )
    if limit is not None:
        statement = statement.limit(limit)
    return list(session.scalars(statement))


def _job_text(job: Job) -> JobText:
    return JobText(
        title=job.title,
        location_raw=job.location_raw,
        description_text=job.description_text,
    )


def apply_result(job: Job, result: ExtractionResult, version: int) -> None:
    """Write every extracted field. Unknown values are stored as unknown, never guessed."""
    work = result.work_mode
    job.work_mode = WorkMode(work.value) if work else WorkMode.UNKNOWN
    job.work_mode_evidence = work.evidence if work else None

    employment = result.employment_type
    job.employment_type = EmploymentType(employment.value) if employment else EmploymentType.UNKNOWN
    job.employment_type_evidence = employment.evidence if employment else None

    level = result.seniority
    job.seniority = Seniority(level.value) if level else Seniority.UNKNOWN
    job.seniority_evidence = level.evidence if level else None

    salary = result.salary
    job.salary_min = salary.minimum if salary else None
    job.salary_max = salary.maximum if salary else None
    job.salary_currency = salary.currency if salary else None
    job.salary_period = SalaryPeriod(salary.period) if salary else None
    job.salary_evidence = salary.evidence if salary else None

    experience = result.experience
    job.min_years_experience = experience.years if experience else None
    job.experience_evidence = experience.evidence if experience else None

    job.locations = list(result.locations)
    job.extraction_version = version


def run_extraction(
    session_factory: sessionmaker[Session],
    version: int = EXTRACTION_VERSION,
    limit: int | None = None,
) -> ExtractionReport:
    with session_factory() as session:
        pending = _pending_ids(session, version, limit)
    report = ExtractionReport(selected=len(pending))

    for job_id in pending:
        try:
            with session_factory() as session, session.begin():
                job = session.get(Job, job_id)
                if job is None:
                    log.warning("extract_job_vanished", job_id=str(job_id))
                    continue
                apply_result(job, extract_job(_job_text(job)), version)
        except Exception as exc:
            log.exception("extract_job_failed", job_id=str(job_id), error=type(exc).__name__)
            report.failed += 1
            report.failed_job_ids.append(str(job_id))
        else:
            report.written += 1
    return report
