"""Employment type from the title or an explicit statement about this role."""

from __future__ import annotations

import re

from app.extraction.matching import find_candidates, single_value
from app.extraction.types import Evidenced, JobText

_TITLE_TYPE = re.compile(
    r"\b(?:full[- ]time|part[- ]time|internship|intern|temporary|temp|contractor|contract)\b",
    re.IGNORECASE,
)
_STATEMENT_TYPE = re.compile(
    r"\b(?:employment|job|position)\s+type\s*:?\s*(?:full|part)[- ]time\b"
    r"|\b(?:full|part)[- ]time\s+(?:role|position|job|opportunity)\b"
    r"|\bcontract\s+(?:role|position|basis|engagement)\b"
    r"|\bthis\s+is\s+an?\s+internship\b"
    r"|\btemporary\s+(?:role|position|job|assignment)\b",
    re.IGNORECASE,
)


def _employment_kind(phrase: str) -> str:
    lowered = phrase.lower()
    if "part" in lowered:
        return "part_time"
    if "full" in lowered:
        return "full_time"
    if "intern" in lowered:
        return "internship"
    if "temp" in lowered:
        return "temporary"
    return "contract"


def extract_employment_type(job: JobText) -> Evidenced | None:
    """Return a type only when all explicit mentions agree. "Full-time Intern" stays unknown."""
    candidates = find_candidates(_TITLE_TYPE, job.title, _employment_kind)
    if job.description_text:
        candidates += find_candidates(_STATEMENT_TYPE, job.description_text, _employment_kind)
    return single_value(candidates)
