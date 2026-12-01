"""Seniority from explicit title levels and leadership phrases.

Job functions such as Product Manager do not establish seniority.
Staff-level titles take precedence over management and seniority keywords.
"""

from __future__ import annotations

import re

from app.extraction.matching import single_value
from app.extraction.types import Evidenced, JobText

_TITLE_LEVELS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("staff_plus", re.compile(r"\bstaff\b|\bprincipal\b", re.IGNORECASE)),
    (
        "manager_plus",
        re.compile(
            r"\b(?:engineering|people)\s+manager\b"
            r"|\bdirector\b|\bhead\s+of\b"
            r"|\bvice president\b|\bvp\b|\bchief\b",
            re.IGNORECASE,
        ),
    ),
    ("senior", re.compile(r"\bsenior\b|\bsr\b\.?", re.IGNORECASE)),
    (
        "entry",
        re.compile(r"\bjunior\b|\bjr\b\.?|\bentry[- ]level\b|\bgraduate\b", re.IGNORECASE),
    ),
    ("intern", re.compile(r"\bintern(?:ship)?\b", re.IGNORECASE)),
)

_DESCRIPTION_LEVELS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("entry", re.compile(r"\b(?:entry|junior)[- ]level\s+(?:role|position|opportunity)\b", re.I)),
    ("senior", re.compile(r"\bsenior[- ]level\s+(?:role|position|opportunity)\b", re.I)),
    (
        "staff_plus",
        re.compile(r"\b(?:staff|principal)[- ]level\s+(?:role|position|opportunity)\b", re.I),
    ),
)


def extract_seniority(job: JobText) -> Evidenced | None:
    for level, pattern in _TITLE_LEVELS:
        match = pattern.search(job.title)
        if match is not None:
            return Evidenced(value=level, evidence=match.group(0))

    candidates: list[Evidenced] = []
    if job.description_text:
        for level, pattern in _DESCRIPTION_LEVELS:
            for match in pattern.finditer(job.description_text):
                candidates.append(Evidenced(value=level, evidence=match.group(0)))

    return single_value(candidates)
