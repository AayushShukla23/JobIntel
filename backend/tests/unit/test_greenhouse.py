"""Fixture-based tests for the Greenhouse integration."""

import json
from pathlib import Path

import httpx
import pytest

from app.ingestion.errors import BoardNotFoundError, ParseError
from app.ingestion.http import JsonHttpClient
from app.ingestion.models import NormalizedJob
from app.ingestion.sources.greenhouse import (
    GreenhouseSource,
    parse_greenhouse_board,
)

FIXTURES = Path(__file__).parents[1] / "fixtures" / "greenhouse"


@pytest.mark.parametrize("slug", ["ag1", "stripe"])
def test_parse_recorded_greenhouse_fixture(slug: str) -> None:
    payload = json.loads((FIXTURES / f"{slug}.json").read_text(encoding="utf-8"))

    jobs = parse_greenhouse_board(payload)

    assert jobs
    assert all(isinstance(job, NormalizedJob) for job in jobs)

    first_raw = payload["jobs"][0]
    first_job = jobs[0]

    assert first_job.source_job_id == str(first_raw["id"])
    assert first_job.source_url == first_raw["absolute_url"]
    assert first_job.apply_url == first_raw["absolute_url"]
    assert first_job.title == first_raw["title"]
    assert first_job.location_raw == first_raw["location"]["name"].strip()
    assert first_job.posted_at is not None
    assert first_job.posted_at.tzinfo is not None
    assert first_job.description_html is not None
    assert "&lt;" not in first_job.description_html
    assert first_job.description_text
    assert "<" not in first_job.description_text


def test_parser_rejects_entire_board_if_one_job_is_malformed() -> None:
    payload = json.loads((FIXTURES / "ag1.json").read_text(encoding="utf-8"))
    valid_job = payload["jobs"][0]
    malformed_job = {**payload["jobs"][1], "title": ""}
    board = {"jobs": [valid_job, malformed_job]}

    with pytest.raises(ParseError, match="board rejected"):
        parse_greenhouse_board(board)


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"jobs": None},
        {"jobs": "not-a-list"},
        {"jobs": [None]},
    ],
)
def test_parser_rejects_invalid_board_shapes(payload: object) -> None:
    with pytest.raises(ParseError):
        parse_greenhouse_board(payload)


def test_parser_rejects_invalid_timestamp() -> None:
    payload = json.loads((FIXTURES / "ag1.json").read_text(encoding="utf-8"))
    payload["jobs"][0]["first_published"] = "not-a-date"

    with pytest.raises(ParseError, match="first_published"):
        parse_greenhouse_board(payload)


def test_greenhouse_source_maps_404_to_board_not_found() -> None:
    fixture_body = (FIXTURES / "jobintel-doesnotexist-000.status-404.txt").read_bytes()

    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            404,
            content=fixture_body,
            request=request,
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as raw_client:
        client = JsonHttpClient(
            raw_client,
            request_interval_seconds=0,
        )
        source = GreenhouseSource(client)

        with pytest.raises(BoardNotFoundError):
            source.fetch_board("jobintel-doesnotexist-000")
