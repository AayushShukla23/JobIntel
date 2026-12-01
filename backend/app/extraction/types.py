"""Result types for rule-based extraction.

Every categorical value carries the literal text it was read from. Unknown stays None.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class JobText:
    """The only inputs extraction may read."""

    title: str
    location_raw: str | None
    description_text: str | None


@dataclass(frozen=True, slots=True)
class Evidenced:
    """A categorical value and the exact substring that supports it."""

    value: str
    evidence: str


@dataclass(frozen=True, slots=True)
class SalaryFinding:
    minimum: Decimal
    maximum: Decimal
    currency: str
    period: str
    evidence: str


@dataclass(frozen=True, slots=True)
class ExperienceFinding:
    years: int
    evidence: str


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    work_mode: Evidenced | None
    employment_type: Evidenced | None
    seniority: Evidenced | None
    salary: SalaryFinding | None
    experience: ExperienceFinding | None
    locations: tuple[str, ...]
