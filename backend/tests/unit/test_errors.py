"""Every failure uses the same error envelope, and the request id matches the header."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.errors import AppError, NotFoundError
from app.main import create_app


def test_unknown_route_uses_error_envelope(settings: Settings) -> None:
    response = TestClient(create_app(settings)).get("/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["request_id"] == response.headers["x-request-id"]


def test_app_error_maps_to_its_status_and_code(settings: Settings) -> None:
    app = create_app(settings)

    @app.get("/raise-not-found")
    def raise_not_found() -> None:
        raise NotFoundError("preference not found", details={"resource": "preference"})

    response = TestClient(app).get("/raise-not-found")
    assert response.status_code == 404
    assert response.json()["error"]["details"] == {"resource": "preference"}


def test_unhandled_exception_returns_generic_500(settings: Settings) -> None:
    app: FastAPI = create_app(settings)

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/boom")
    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL"
    assert "secret internal detail" not in response.text
    assert response.headers["x-request-id"] == body["error"]["request_id"]


def test_app_error_base_defaults_to_internal() -> None:
    assert AppError("x").status_code == 500
