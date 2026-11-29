"""Structured JSON logging and the per-request id context."""

from __future__ import annotations

import logging
import re
from contextvars import ContextVar
from uuid import uuid4

import structlog

_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


def configure_logging(level: str) -> None:
    """Configure structlog to emit one JSON object per log line."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelNamesMapping()[level]),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False,
    )


def resolve_request_id(incoming: str | None) -> str:
    """Keep a caller-supplied id only if it is short and safe; otherwise mint one."""
    if incoming is not None and _SAFE_REQUEST_ID.fullmatch(incoming):
        return incoming
    return str(uuid4())


def get_request_id() -> str | None:
    return request_id_var.get()
