"""Liveness endpoint and request-id behaviour."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_is_ok(settings: Settings) -> None:
    response = TestClient(create_app(settings)).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_response_always_carries_a_request_id(settings: Settings) -> None:
    response = TestClient(create_app(settings)).get("/health")
    assert response.headers["x-request-id"]


def test_caller_request_id_is_echoed(settings: Settings) -> None:
    response = TestClient(create_app(settings)).get(
        "/health", headers={"X-Request-ID": "trace-abc-123"}
    )
    assert response.headers["x-request-id"] == "trace-abc-123"


def test_unsafe_request_id_is_replaced(settings: Settings) -> None:
    response = TestClient(create_app(settings)).get(
        "/health", headers={"X-Request-ID": "bad id;rm -rf"}
    )
    assert response.headers["x-request-id"] != "bad id;rm -rf"
    assert len(response.headers["x-request-id"]) == 36  # uuid4 string
