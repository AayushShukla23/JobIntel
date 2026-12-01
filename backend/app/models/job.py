"""Jobs: one row per listing from an ATS source, with search and vector columns.
Unknown facts stay NULL or 'unknown'. Nothing is estimated at this layer.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CHAR,
    CheckConstraint,
    DateTime,
    FetchedValue,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, enum_column
from app.schemas.enums import (
    EmploymentType,
    JobStatus,
    SalaryPeriod,
    Seniority,
    Source,
    WorkMode,
)

EMBEDDING_DIM = 384


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source", "source_job_id", name="uq_jobs_source_source_job_id"),
        CheckConstraint(
            "salary_evidence IS NOT NULL OR (salary_min IS NULL AND salary_max IS NULL)",
            name="salary_requires_evidence",
        ),
        CheckConstraint(
            "canonical_job_id IS NULL OR canonical_job_id <> id",
            name="not_self_canonical",
        ),
        CheckConstraint(
            "(work_mode = 'unknown') = (work_mode_evidence IS NULL)",
            name="work_mode_evidence_biconditional",
        ),
        CheckConstraint(
            "(employment_type = 'unknown') = (employment_type_evidence IS NULL)",
            name="employment_type_evidence_biconditional",
        ),
        CheckConstraint(
            "(seniority = 'unknown') = (seniority_evidence IS NULL)",
            name="seniority_evidence_biconditional",
        ),
        CheckConstraint(
            "(min_years_experience IS NULL) = (experience_evidence IS NULL)",
            name="experience_evidence_biconditional",
        ),
        Index(
            "ix_jobs_search_tsv_gin",
            "search_tsv",
            postgresql_using="gin",
            postgresql_where=text("status = 'active'"),
        ),
        Index(
            "ix_jobs_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
            postgresql_where=text("status = 'active'"),
        ),
        Index("ix_jobs_status_work_mode_employment_type", "status", "work_mode", "employment_type"),
        Index("ix_jobs_company_id", "company_id"),
        Index("ix_jobs_dedup_key", "dedup_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", name="fk_jobs_company_id_companies")
    )
    source: Mapped[Source] = mapped_column(enum_column(Source, "source"))
    source_job_id: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    apply_url: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    title_normalized: Mapped[str] = mapped_column(Text)
    description_text: Mapped[str] = mapped_column(Text)
    description_html: Mapped[str | None] = mapped_column(Text)
    location_raw: Mapped[str] = mapped_column(Text, server_default=text("''"))
    locations: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )
    work_mode: Mapped[WorkMode] = mapped_column(
        enum_column(WorkMode, "work_mode"),
        default=WorkMode.UNKNOWN,
        server_default=text("'unknown'"),
    )
    work_mode_evidence: Mapped[str | None] = mapped_column(Text)
    employment_type: Mapped[EmploymentType] = mapped_column(
        enum_column(EmploymentType, "employment_type"),
        default=EmploymentType.UNKNOWN,
        server_default=text("'unknown'"),
    )
    employment_type_evidence: Mapped[str | None] = mapped_column(Text)
    salary_min: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    salary_max: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    salary_currency: Mapped[str | None] = mapped_column(CHAR(3))
    salary_period: Mapped[SalaryPeriod | None] = mapped_column(
        enum_column(SalaryPeriod, "salary_period")
    )
    salary_evidence: Mapped[str | None] = mapped_column(Text)
    seniority: Mapped[Seniority] = mapped_column(
        enum_column(Seniority, "seniority"),
        default=Seniority.UNKNOWN,
        server_default=text("'unknown'"),
    )
    seniority_evidence: Mapped[str | None] = mapped_column(Text)
    min_years_experience: Mapped[int | None] = mapped_column(Integer)
    experience_evidence: Mapped[str | None] = mapped_column(Text)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    status: Mapped[JobStatus] = mapped_column(
        enum_column(JobStatus, "status"),
        default=JobStatus.ACTIVE,
        server_default=text("'active'"),
    )
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    content_hash: Mapped[str] = mapped_column(String(64))
    dedup_key: Mapped[str] = mapped_column(Text)
    canonical_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", name="fk_jobs_canonical_job_id_jobs")
    )
    # 0 means "not extracted yet". EXTRACTION_VERSION starts at 1, so 0 is always pending.
    extraction_version: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    # Maintained by the jobs_search_tsv_trg trigger, never set by application code.
    search_tsv: Mapped[str | None] = mapped_column(TSVECTOR, server_default=FetchedValue())
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))
    embedding_model: Mapped[str | None] = mapped_column(Text)
    embedding_text_hash: Mapped[str | None] = mapped_column(String(64))