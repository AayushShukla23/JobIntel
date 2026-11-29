"""Liveness endpoint. Readiness (database, models, ingestion age) comes in a later step."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

router = APIRouter(tags=["health"])


class HealthStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]


@router.get("/health", response_model=HealthStatus)
def liveness() -> HealthStatus:
    return HealthStatus(status="ok")
