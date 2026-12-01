"""Load and validate the company board list used by ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.schemas.enums import Source

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,99}$")]


class CompanyEntry(BaseModel):
    """One company board to ingest. The slug is the public board token."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    slug: Slug
    name: str = Field(min_length=1, max_length=200)


class CompanyBoards(BaseModel):
    """All configured boards, grouped by ATS source."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    greenhouse: list[CompanyEntry] = Field(default_factory=list)
    lever: list[CompanyEntry] = Field(default_factory=list)
    ashby: list[CompanyEntry] = Field(default_factory=list)

    @field_validator("greenhouse", "lever", "ashby")
    @classmethod
    def _no_duplicate_slugs(cls, entries: list[CompanyEntry]) -> list[CompanyEntry]:
        slugs = [entry.slug for entry in entries]
        duplicates = sorted({slug for slug in slugs if slugs.count(slug) > 1})
        if duplicates:
            raise ValueError(f"duplicate board slugs: {duplicates}")
        return entries

    def entries_for(self, source: Source) -> list[CompanyEntry]:
        by_source = {
            Source.GREENHOUSE: self.greenhouse,
            Source.LEVER: self.lever,
            Source.ASHBY: self.ashby,
        }
        return by_source[source]


def load_company_boards(path: Path) -> CompanyBoards:
    """Parse companies.yaml. An empty file means no boards are configured."""
    raw: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        raw = {}
    return CompanyBoards.model_validate(raw)
