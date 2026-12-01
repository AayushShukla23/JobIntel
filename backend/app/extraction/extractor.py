"""Single entry point for rule-based extraction. Pure: no database or network access."""

from __future__ import annotations

from app.extraction.employment import extract_employment_type
from app.extraction.experience import extract_experience
from app.extraction.locations import extract_locations
from app.extraction.salary import extract_salary
from app.extraction.seniority import extract_seniority
from app.extraction.types import ExtractionResult, JobText
from app.extraction.work_mode import extract_work_mode


def extract_job(job: JobText) -> ExtractionResult:
    return ExtractionResult(
        work_mode=extract_work_mode(job),
        employment_type=extract_employment_type(job),
        seniority=extract_seniority(job),
        salary=extract_salary(job),
        experience=extract_experience(job),
        locations=extract_locations(job),
    )
