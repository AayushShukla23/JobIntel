"""Greenhouse Job Board API client and strict response parser."""

from __future__ import annotations

from datetime import datetime
from html import unescape
from html.parser import HTMLParser
from typing import Any, ClassVar
from urllib.parse import quote

from app.ingestion.errors import ParseError
from app.ingestion.http import JsonHttpClient
from app.ingestion.models import NormalizedJob

GREENHOUSE_API = "https://boards-api.greenhouse.io/v1/boards"


class _PlainTextExtractor(HTMLParser):
    """Extract readable text from HTML while separating block elements."""

    _BLOCK_TAGS: ClassVar[set[str]] = {
        "address",
        "article",
        "blockquote",
        "br",
        "dd",
        "div",
        "dl",
        "dt",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "li",
        "main",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "td",
        "th",
        "tr",
        "ul",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._ignored_depth += 1
        elif self._ignored_depth == 0 and tag in self._BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._ignored_depth:
            self._ignored_depth -= 1
        elif self._ignored_depth == 0 and tag in self._BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self._ignored_depth == 0:
            self.parts.append(data)


def _required_string(job: dict[str, Any], field: str, index: int) -> str:
    value = job.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"Job {index}: missing or invalid {field!r}")
    return value.strip()


def _parse_job(raw: Any, index: int) -> NormalizedJob:
    if not isinstance(raw, dict):
        raise ParseError(f"Job {index}: expected an object")

    source_id = raw.get("id")
    if isinstance(source_id, bool) or not isinstance(source_id, (int, str)):
        raise ParseError(f"Job {index}: missing or invalid 'id'")
    source_job_id = str(source_id).strip()
    if not source_job_id:
        raise ParseError(f"Job {index}: empty 'id'")

    source_url = _required_string(raw, "absolute_url", index)
    title = _required_string(raw, "title", index)
    content = _required_string(raw, "content", index)
    published = _required_string(raw, "first_published", index)

    location = raw.get("location")
    if not isinstance(location, dict):
        raise ParseError(f"Job {index}: missing or invalid 'location'")

    location_name = location.get("name")
    if not isinstance(location_name, str) or not location_name.strip():
        raise ParseError(f"Job {index}: missing or invalid 'location.name'")

    try:
        posted_at = datetime.fromisoformat(published)
    except ValueError as exc:
        raise ParseError(f"Job {index}: invalid 'first_published' timestamp") from exc

    description_html = unescape(content)
    extractor = _PlainTextExtractor()

    try:
        extractor.feed(description_html)
        extractor.close()
    except Exception as exc:
        raise ParseError(f"Job {index}: invalid HTML in 'content'") from exc

    description_text = " ".join("".join(extractor.parts).split())

    return NormalizedJob(
        source_job_id=source_job_id,
        source_url=source_url,
        apply_url=source_url,
        title=title,
        description_html=description_html,
        description_text=description_text,
        location_raw=location_name.strip(),
        posted_at=posted_at,
    )


def parse_greenhouse_board(payload: Any) -> list[NormalizedJob]:
    """Parse a complete Greenhouse board response or reject the whole board."""
    if not isinstance(payload, dict):
        raise ParseError("Greenhouse response must be an object")

    raw_jobs = payload.get("jobs")
    if not isinstance(raw_jobs, list):
        raise ParseError("Greenhouse response is missing the 'jobs' list")

    parsed: list[NormalizedJob] = []
    for index, raw_job in enumerate(raw_jobs):
        try:
            parsed.append(_parse_job(raw_job, index))
        except ParseError as exc:
            raise ParseError(f"Greenhouse board rejected: {exc}") from exc

    return parsed


class GreenhouseSource:
    """Fetch and parse jobs from a public Greenhouse job board."""

    def __init__(self, client: JsonHttpClient | None = None) -> None:
        self._client = client or JsonHttpClient()

    def fetch_board(self, slug: str) -> list[NormalizedJob]:
        url = f"{GREENHOUSE_API}/{quote(slug, safe='')}/jobs?content=true"
        payload = self._client.get_json(url)
        return parse_greenhouse_board(payload)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> GreenhouseSource:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
