"""Importing this package registers every model on Base.metadata (used by Alembic)."""

from app.models.company import Company
from app.models.job import Job

__all__ = ["Company", "Job"]
