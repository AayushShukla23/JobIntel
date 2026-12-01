"""Shared HTTP transport for ATS ingestion sources."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import httpx

from app.ingestion.errors import BoardNotFoundError, FetchError

USER_AGENT = "JobIntel/0.1 (+https://github.com/AayushShukla23/JobIntel)"


class JsonHttpClient:
    """GET JSON with request spacing, bounded retries, and consistent errors."""

    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        timeout_seconds: float = 30.0,
        request_interval_seconds: float = 2.0,
        max_attempts: int = 3,
        backoff_seconds: float = 1.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")

        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=httpx.Timeout(timeout_seconds),
        )
        self._client.headers["User-Agent"] = USER_AGENT

        self._request_interval = request_interval_seconds
        self._max_attempts = max_attempts
        self._backoff_seconds = backoff_seconds
        self._sleep = sleep
        self._clock = clock
        self._last_request_at: float | None = None

    def _wait_for_request_slot(self) -> None:
        if self._last_request_at is not None:
            elapsed = self._clock() - self._last_request_at
            remaining = self._request_interval - elapsed
            if remaining > 0:
                self._sleep(remaining)

        self._last_request_at = self._clock()

    def get_json(self, url: str) -> Any:
        """Fetch a JSON response, retrying transient failures up to max_attempts."""
        for attempt in range(self._max_attempts):
            self._wait_for_request_slot()

            try:
                response = self._client.get(url)
            except httpx.TransportError as exc:
                if attempt == self._max_attempts - 1:
                    raise FetchError(
                        f"Request failed after {self._max_attempts} attempts: {exc}"
                    ) from exc

                self._sleep(self._backoff_seconds * (2**attempt))
                continue

            if response.status_code == 404:
                raise BoardNotFoundError(f"Board not found: {url}")

            if response.status_code == 429 or response.status_code >= 500:
                if attempt == self._max_attempts - 1:
                    raise FetchError(
                        f"Upstream returned HTTP {response.status_code} "
                        f"after {self._max_attempts} attempts"
                    )

                self._sleep(self._backoff_seconds * (2**attempt))
                continue

            if response.is_error:
                raise FetchError(f"Upstream returned HTTP {response.status_code}")

            try:
                return response.json()
            except ValueError as exc:
                raise FetchError("Upstream returned invalid JSON") from exc

        raise FetchError("Request failed without a response")

    def close(self) -> None:
        """Close the underlying client when this instance owns it."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> JsonHttpClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
