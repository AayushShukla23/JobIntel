"""Deterministic normalisation and hashing used for change detection."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from app.ingestion.models import NormalizedJob

_WHITESPACE = re.compile(r"\s+")


def collapse_whitespace(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


def normalize_title(title: str) -> str:
    """Stored in title_normalized. Case-folded for search and matching."""
    return collapse_whitespace(unicodedata.normalize("NFKC", title).casefold())


def content_hash(job: NormalizedJob) -> str:
    """Hash the fields whose change counts as a job update.

    The title keeps its case, so a visible capitalisation change still updates the stored title.
    description_html is excluded on purpose: markup-only changes are not content changes.
    """
    payload = {
        "title": collapse_whitespace(job.title),
        "apply_url": job.apply_url,
        "location_raw": job.location_raw,
        "description_text": collapse_whitespace(job.description_text or ""),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def normalize_location(location: str | None) -> str:
    """Normalize a raw location for cross-source duplicate matching."""
    if not location:
        return ""
    return collapse_whitespace(unicodedata.normalize("NFKC", location).casefold())


def build_dedup_key(company_slug: str, title: str, location: str | None) -> str:
    """Build a stable company/title/location key for cross-source matching."""
    normalized_slug = normalize_title(company_slug)
    normalized_job_title = normalize_title(title)
    normalized_job_location = normalize_location(location)
    return f"{normalized_slug}|{normalized_job_title}|{normalized_job_location}"
