"""Companies: one row per (ATS source, board slug)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import REAL, CheckConstraint, DateTime, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, enum_column
from app.schemas.enums import EmployerType, IndustrySource, Source


class Company(Base):
    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint("source", "source_slug", name="uq_companies_source_slug"),
        CheckConstraint(
            "industry_confidence IS NULL OR (industry_confidence >= 0 AND industry_confidence <= 1)",
            name="industry_confidence_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    source: Mapped[Source] = mapped_column(enum_column(Source, "source"))
    source_slug: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(Text)
    industry: Mapped[str | None] = mapped_column(Text)
    industry_source: Mapped[IndustrySource] = mapped_column(
        enum_column(IndustrySource, "industry_source"),
        default=IndustrySource.UNKNOWN,
        server_default=text("'unknown'"),
    )
    industry_confidence: Mapped[float | None] = mapped_column(REAL)
    employer_type: Mapped[EmployerType] = mapped_column(
        enum_column(EmployerType, "employer_type"),
        default=EmployerType.UNKNOWN,
        server_default=text("'unknown'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
