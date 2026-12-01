"""Source-agnostic record produced by parsers and consumed by persistence.

Unknown values stay None. Parsers never guess.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class NormalizedJob:
    source_job_id: str
    source_url: str
    apply_url: str
    title: str
    description_html: str | None
    description_text: str | None
    location_raw: str | None
    posted_at: datetime | None
