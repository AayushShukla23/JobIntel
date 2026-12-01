"""Lever Postings API client and strict response parser."""

from __future__ import annotations

from datetime import UTC, datetime
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote

from app.ingestion.errors import ParseError
from app.ingestion.http import JsonHttpClient
from app.ingestion.models import NormalizedJob

LEVER_API = "https://api.lever.co/v0/postings"


class _TextExtractor(HTMLParser):
    """Extract readable text from HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3"}:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"p", "div", "li", "ul", "ol", "h1", "h2", "h3"}:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _required_string(job: dict[str, Any], field: str, index: int) -> str:
    value = job.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"Job {index}: missing or invalid {field!r}")
    return value.strip()


def _parse_job(raw: Any, index: int) -> NormalizedJob:
    if not isinstance(raw, dict):
        raise ParseError(f"Job {index}: expected an object")

    source_job_id = _required_string(raw, "id", index)
    title = _required_string(raw, "text", index)
    source_url = _required_string(raw, "hostedUrl", index)
    apply_url = _required_string(raw, "applyUrl", index)

    categories = raw.get("categories")
    if not isinstance(categories, dict):
        raise ParseError(f"Job {index}: missing or invalid 'categories'")

    location = categories.get("location")
    if location is not None and not isinstance(location, str):
        raise ParseError(f"Job {index}: invalid 'categories.location'")
    location_raw = location.strip() if isinstance(location, str) and location.strip() else None

    description_html_raw = raw.get("description")
    if not isinstance(description_html_raw, str):
        raise ParseError(f"Job {index}: missing or invalid 'description'")

    description_html = unescape(description_html_raw)
    description_plain = raw.get("descriptionPlain")

    if description_plain is not None and not isinstance(description_plain, str):
        raise ParseError(f"Job {index}: invalid 'descriptionPlain'")

    if isinstance(description_plain, str) and description_plain.strip():
        description_text = " ".join(description_plain.split())
    else:
        extractor = _TextExtractor()
        try:
            extractor.feed(description_html)
            extractor.close()
        except Exception as exc:
            raise ParseError(f"Job {index}: invalid HTML in 'description'") from exc
        description_text = " ".join("".join(extractor.parts).split())

    created_at = raw.get("createdAt")
    posted_at = None
    if created_at is not None:
        if isinstance(created_at, bool) or not isinstance(created_at, int):
            raise ParseError(f"Job {index}: invalid 'createdAt' timestamp")
        try:
            posted_at = datetime.fromtimestamp(created_at / 1000, tz=UTC)
        except (OverflowError, OSError, ValueError) as exc:
            raise ParseError(f"Job {index}: invalid 'createdAt' timestamp") from exc

    return NormalizedJob(
        source_job_id=source_job_id,
        source_url=source_url,
        apply_url=apply_url,
        title=title,
        description_html=description_html,
        description_text=description_text or None,
        location_raw=location_raw,
        posted_at=posted_at,
    )


def parse_lever_board(payload: Any) -> list[NormalizedJob]:
    """Parse a complete Lever board response or reject the entire board."""
    if not isinstance(payload, list):
        raise ParseError("Lever response must be a list")

    parsed: list[NormalizedJob] = []
    for index, raw_job in enumerate(payload):
        try:
            parsed.append(_parse_job(raw_job, index))
        except ParseError as exc:
            raise ParseError(f"Lever board rejected: {exc}") from exc

    return parsed


class LeverSource:
    """Fetch and parse jobs from a public Lever postings board."""

    def __init__(self, client: JsonHttpClient | None = None) -> None:
        self._client = client or JsonHttpClient()

    def fetch_board(self, slug: str) -> list[NormalizedJob]:
        url = f"{LEVER_API}/{quote(slug, safe='')}?mode=json"
        payload = self._client.get_json(url)
        return parse_lever_board(payload)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> LeverSource:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
