"""Helpers for literal phrase matching. A value is returned only when the text states it."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence

from app.extraction.types import Evidenced


def find_candidates(
    pattern: re.Pattern[str], text: str, classify: Callable[[str], str]
) -> list[Evidenced]:
    return [
        Evidenced(value=classify(match.group(0)), evidence=match.group(0))
        for match in pattern.finditer(text)
    ]


def single_value(candidates: Sequence[Evidenced]) -> Evidenced | None:
    """Return the first candidate only when every candidate agrees on the value."""
    if not candidates:
        return None
    if len({candidate.value for candidate in candidates}) != 1:
        return None
    return candidates[0]
