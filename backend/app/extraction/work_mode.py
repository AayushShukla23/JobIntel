"""Work mode from the location, the title, or an explicit statement about this role."""

from __future__ import annotations

import re

from app.extraction.matching import find_candidates, single_value
from app.extraction.types import Evidenced, JobText

_KEYWORD = re.compile(r"\b(?:remote|hybrid|on-?site|in-office|in office)\b", re.IGNORECASE)
# Only statements about this role count. "remote-first company" describes culture, not the role.
_ROLE_STATEMENT = re.compile(
    r"\b(?:fully|completely|100%)\s+remote\b"
    r"|\b(?:this|the)\s+(?:role|position|job)\s+is\s+(?:(?:a|an|fully)\s+)*"
    r"(?:remote|hybrid|on-?site)\b",
    re.IGNORECASE,
)


def _work_mode_of(phrase: str) -> str:
    lowered = phrase.lower()
    if "remote" in lowered:
        return "remote"
    if "hybrid" in lowered:
        return "hybrid"
    return "onsite"


def extract_work_mode(job: JobText) -> Evidenced | None:
    """Return a work mode only when all explicit mentions agree. Conflicts stay unknown."""
    candidates: list[Evidenced] = []
    if job.location_raw:
        candidates += find_candidates(_KEYWORD, job.location_raw, _work_mode_of)
    candidates += find_candidates(_KEYWORD, job.title, _work_mode_of)
    if job.description_text:
        candidates += find_candidates(_ROLE_STATEMENT, job.description_text, _work_mode_of)
    return single_value(candidates)
