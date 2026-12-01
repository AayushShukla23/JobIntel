"""Fixture-based tests for the Lever integration."""

import json
from pathlib import Path

import httpx
import pytest

from app.ingestion.errors import BoardNotFoundError, ParseError
from app.ingestion.http import JsonHttpClient
from app.ingestion.models import NormalizedJob
from app.ingestion.sources.lever import LeverSource, parse_lever_board

FIXTURES = Path(__file__).parents[1] / "fixtures" / "lever"


@pytest.mark.parametrize("slug", ["bellotalabs", "doxel", "hevodata"])
def test_parse_recorded_lever_fixture(slug: str) -> None:
    payload = json.loads((FIXTURES / f"{slug}.json").read_text(encoding="utf-8"))

    jobs = parse_lever_board(payload)

    assert jobs
    assert all(isinstance(job, NormalizedJob) for job in jobs)

    first_raw = payload[0]
    first_job = jobs[0]

    assert first_job.source_job_id == first_raw["id"]
    assert first_job.source_url == first_raw["hostedUrl"]
    assert first_job.apply_url == first_raw["applyUrl"]
    assert first_job.title == first_raw["text"]
    assert first_job.location_raw == first_raw["categories"]["location"]
    assert first_job.posted_at is not None
    assert first_job.posted_at.tzinfo is not None
    assert first_job.description_html is not None
    assert first_job.description_text


def test_parser_rejects_entire_board_if_one_job_is_malformed() -> None:
    payload = json.loads((FIXTURES / "bellotalabs.json").read_text(encoding="utf-8"))
    malformed = {**payload[1], "text": ""}

    with pytest.raises(ParseError, match="board rejected"):
        parse_lever_board([payload[0], malformed])


@pytest.mark.parametrize(
    "payload",
    [None, {}, "not-a-list", [None], [{"id": "abc"}]],
)
def test_parser_rejects_invalid_board_shapes(payload: object) -> None:
    with pytest.raises(ParseError):
        parse_lever_board(payload)


def test_parser_rejects_invalid_created_at() -> None:
    payload = json.loads((FIXTURES / "bellotalabs.json").read_text(encoding="utf-8"))
    payload[0]["createdAt"] = "not-a-timestamp"

    with pytest.raises(ParseError, match="createdAt"):
        parse_lever_board(payload)


def test_lever_source_maps_404_to_board_not_found() -> None:
    fixture_body = (FIXTURES / "not_found.txt").read_bytes()

    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, content=fixture_body, request=request)

    with httpx.Client(transport=httpx.MockTransport(respond)) as raw_client:
        client = JsonHttpClient(raw_client, request_interval_seconds=0)
        source = LeverSource(client)

        with pytest.raises(BoardNotFoundError):
            source.fetch_board("jobintel-doesnotexist-000")
