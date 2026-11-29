"""Application factory: middleware, exception handlers and routers. No business logic here."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from time import perf_counter

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api import health
from app.config import Settings, get_settings
from app.core.errors import internal_error_response, register_exception_handlers
from app.core.logging import configure_logging, request_id_var, resolve_request_id

log = structlog.get_logger("app.request")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title="JobIntel API", version="0.1.0")
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,  # explicit allowlist, never a wildcard
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Admin-Token"],
        expose_headers=["X-Request-ID"],
    )
    register_exception_handlers(app)

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = resolve_request_id(request.headers.get("x-request-id"))
        token = request_id_var.set(request_id)
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started = perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                # Catch here so even unexpected failures get the envelope and the request id.
                log.exception("unhandled_error", method=request.method, path=request.url.path)
                response = internal_error_response()
            response.headers["X-Request-ID"] = request_id
            log.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                latency_ms=round((perf_counter() - started) * 1000, 2),
            )
            return response
        finally:
            structlog.contextvars.clear_contextvars()
            request_id_var.reset(token)

    app.include_router(health.router)
    return app
