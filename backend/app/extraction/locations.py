"""Locations for unambiguous 'City, Region' strings only. Anything else stays empty."""

from __future__ import annotations

import re

from app.extraction.types import JobText

_PLACE = re.compile(r"[A-Z][A-Za-z.'\- ]{1,60},\s*[A-Z][A-Za-z.'\- ]{1,60}")
_NOT_A_PLACE = re.compile(r"remote|hybrid|on-?site|in-office|in office", re.IGNORECASE)


def extract_locations(job: JobText) -> tuple[str, ...]:
    if not job.location_raw:
        return ()
    places: list[str] = []
    for part in re.split(r"[;|]", job.location_raw):
        candidate = part.strip()
        if _PLACE.fullmatch(candidate) and not _NOT_A_PLACE.search(candidate):
            places.append(candidate)
    return tuple(places)
