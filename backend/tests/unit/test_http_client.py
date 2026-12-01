"""Unit tests for the shared ingestion HTTP client."""

from collections.abc import Callable

import httpx
import pytest

from app.ingestion.errors import BoardNotFoundError, FetchError
from app.ingestion.http import USER_AGENT, JsonHttpClient


def make_client(
    handler: Callable[[httpx.Request], httpx.Response],
    sleeps: list[float],
    *,
    max_attempts: int = 3,
) -> JsonHttpClient:
    raw_client = httpx.Client(transport=httpx.MockTransport(handler))
    return JsonHttpClient(
        raw_client,
        request_interval_seconds=0,
        max_attempts=max_attempts,
        sleep=sleeps.append,
    )


def test_successful_request_returns_json_and_sets_user_agent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["User-Agent"] == USER_AGENT
        return httpx.Response(200, json={"jobs": []}, request=request)

    with make_client(handler, []) as client:
        assert client.get_json("https://example.com/jobs") == {"jobs": []}


def test_retries_rate_limit_then_succeeds() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    with make_client(handler, sleeps) as client:
        assert client.get_json("https://example.com/jobs") == {"ok": True}

    assert calls == 2
    assert sleeps == [1.0]


def test_retries_server_error_with_exponential_backoff() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls < 3:
            return httpx.Response(503, request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    with make_client(handler, sleeps) as client:
        assert client.get_json("https://example.com/jobs") == {"ok": True}

    assert calls == 3
    assert sleeps == [1.0, 2.0]


def test_transport_error_is_retried() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectError("connection failed", request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    with make_client(handler, sleeps) as client:
        assert client.get_json("https://example.com/jobs") == {"ok": True}

    assert calls == 2
    assert sleeps == [1.0]


def test_exhausted_retries_raise_fetch_error() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503, request=request)

    with make_client(handler, sleeps) as client, pytest.raises(FetchError, match="503"):
        client.get_json("https://example.com/jobs")

    assert calls == 3
    assert sleeps == [1.0, 2.0]


def test_404_raises_board_not_found_without_retry() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404, request=request)

    with make_client(handler, sleeps) as client, pytest.raises(BoardNotFoundError):
        client.get_json("https://example.com/jobs")

    assert calls == 1
    assert sleeps == []


def test_other_client_errors_are_not_retried() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(400, request=request)

    with make_client(handler, sleeps) as client, pytest.raises(FetchError, match="400"):
        client.get_json("https://example.com/jobs")

    assert calls == 1
    assert sleeps == []


def test_invalid_json_raises_fetch_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json", request=request)

    with make_client(handler, []) as client, pytest.raises(FetchError, match="invalid JSON"):
        client.get_json("https://example.com/jobs")
