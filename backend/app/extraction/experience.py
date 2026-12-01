"""Minimum years of experience from requirement sentences.

Sentences about the company's own experience, or about preferred experience, are skipped.
"""

from __future__ import annotations

import re

from app.extraction.types import ExperienceFinding, JobText

_YEARS = re.compile(
    r"\b(?P<low>\d{1,2})"
    r"(?:\s*\+|\s*plus|\s*(?:-|\u2013|to)\s*\d{1,2})?"
    r"\s+years?\s+(?:of\s+)?"
    r"(?:(?:professional|relevant|hands-on|industry|software|commercial|direct)\s+)*"
    r"experience\b",
    re.IGNORECASE,
)
_NOT_A_REQUIREMENT = re.compile(
    r"\b(?:we|team|company|founders?)\s+(?:have|has|had)\b"
    r"|\bwe['\u2019]ve\b"
    r"|\bour\s+(?:team|company|founders?)\b"
    r"|\bfounded\b"
    r"|\bpreferred\b|\bnice to have\b|\bbonus\b|\bideally\b|\ba plus\b|\bdesirable\b",
    re.IGNORECASE,
)


def _sentence_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind(char, 0, start) for char in ".!?\n")
    boundaries = [index for index in (text.find(char, end) for char in ".!?\n") if index != -1]
    right = min(boundaries) if boundaries else len(text)
    return text[left + 1 : right]


def extract_experience(job: JobText) -> ExperienceFinding | None:
    """Return the minimum years only when every requirement sentence agrees."""
    if not job.description_text:
        return None
    text = job.description_text
    findings: list[ExperienceFinding] = []
    for match in _YEARS.finditer(text):
        sentence = _sentence_around(text, match.start(), match.end())
        if _NOT_A_REQUIREMENT.search(sentence):
            continue
        findings.append(ExperienceFinding(years=int(match.group("low")), evidence=match.group(0)))
    if not findings:
        return None
    if len({finding.years for finding in findings}) != 1:
        return None
    return findings[0]
