"""initial schema: companies and jobs

Revision ID: 0001_initial_schema
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EMBEDDING_DIM = 384

# Weighted full-text vector: title (A), company name (B), description (C).
# Skill terms are added by a later migration when extraction exists.
TRIGGER_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION jobs_search_tsv_update() RETURNS trigger AS $$
DECLARE
    company_name text;
BEGIN
    SELECT name INTO company_name FROM companies WHERE id = NEW.company_id;
    NEW.search_tsv :=
        setweight(to_tsvector('english', coalesce(NEW.title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(company_name, '')), 'B') ||
        setweight(to_tsvector('english', coalesce(NEW.description_text, '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""


def _enum(table: str, column: str, *values: str) -> sa.Enum:
    """CHECK-constrained text column. The constraint name matches the ORM's naming convention."""
    return sa.Enum(
        *values,
        name=f"ck_{table}_{column}",
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
    )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.create_table(
        "companies",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "source",
            _enum("companies", "source", "greenhouse", "lever", "ashby"),
            nullable=False,
        ),
        sa.Column("source_slug", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("website", sa.Text(), nullable=True),
        sa.Column("industry", sa.Text(), nullable=True),
        sa.Column(
            "industry_source",
            _enum("companies", "industry_source", "manual", "llm", "unknown"),
            server_default=sa.text("'unknown'"),
            nullable=False,
        ),
        sa.Column("industry_confidence", sa.REAL(), nullable=True),
        sa.Column(
            "employer_type",
            _enum(
                "companies",
                "employer_type",
                "startup",
                "scaleup",
                "enterprise",
                "research_org",
                "nonprofit",
                "agency",
                "unknown",
            ),
            server_default=sa.text("'unknown'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_companies"),
        sa.UniqueConstraint("source", "source_slug", name="uq_companies_source_slug"),
        sa.CheckConstraint(
            "industry_confidence IS NULL OR (industry_confidence >= 0 AND industry_confidence <= 1)",
            name="ck_companies_industry_confidence_range",
        ),
    )

    op.create_table(
        "jobs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "source",
            _enum("jobs", "source", "greenhouse", "lever", "ashby"),
            nullable=False,
        ),
        sa.Column("source_job_id", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("apply_url", sa.Text(), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("title_normalized", sa.Text(), nullable=False),
        sa.Column("description_text", sa.Text(), nullable=False),
        sa.Column("description_html", sa.Text(), nullable=True),
        sa.Column("location_raw", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column(
            "locations",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "work_mode",
            _enum("jobs", "work_mode", "onsite", "hybrid", "remote", "unknown"),
            server_default=sa.text("'unknown'"),
            nullable=False,
        ),
        sa.Column(
            "employment_type",
            _enum(
                "jobs",
                "employment_type",
                "full_time",
                "part_time",
                "contract",
                "internship",
                "temporary",
                "unknown",
            ),
            server_default=sa.text("'unknown'"),
            nullable=False,
        ),
        sa.Column("salary_min", sa.Numeric(12, 2), nullable=True),
        sa.Column("salary_max", sa.Numeric(12, 2), nullable=True),
        sa.Column("salary_currency", sa.CHAR(3), nullable=True),
        sa.Column(
            "salary_period",
            _enum("jobs", "salary_period", "year", "month", "hour"),
            nullable=True,
        ),
        sa.Column("salary_evidence", sa.Text(), nullable=True),
        sa.Column(
            "seniority",
            _enum(
                "jobs",
                "seniority",
                "intern",
                "entry",
                "mid",
                "senior",
                "staff_plus",
                "manager_plus",
                "unknown",
            ),
            server_default=sa.text("'unknown'"),
            nullable=False,
        ),
        sa.Column("min_years_experience", sa.Integer(), nullable=True),
        sa.Column("experience_evidence", sa.Text(), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "first_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "last_changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "status",
            _enum("jobs", "status", "active", "expired"),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column("expired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("dedup_key", sa.Text(), nullable=False),
        sa.Column("canonical_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "extraction_version",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("search_tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column("embedding", Vector(EMBEDDING_DIM), nullable=True),
        sa.Column("embedding_model", sa.Text(), nullable=True),
        sa.Column("embedding_text_hash", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_jobs"),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"], name="fk_jobs_company_id_companies"
        ),
        sa.ForeignKeyConstraint(
            ["canonical_job_id"], ["jobs.id"], name="fk_jobs_canonical_job_id_jobs"
        ),
        sa.UniqueConstraint("source", "source_job_id", name="uq_jobs_source_source_job_id"),
        sa.CheckConstraint(
            "salary_evidence IS NOT NULL OR (salary_min IS NULL AND salary_max IS NULL)",
            name="ck_jobs_salary_requires_evidence",
        ),
        sa.CheckConstraint(
            "canonical_job_id IS NULL OR canonical_job_id <> id",
            name="ck_jobs_not_self_canonical",
        ),
    )

    op.execute(TRIGGER_FUNCTION_SQL)
    op.execute(
        "CREATE TRIGGER jobs_search_tsv_trg "
        "BEFORE INSERT OR UPDATE OF title, description_text, company_id ON jobs "
        "FOR EACH ROW EXECUTE FUNCTION jobs_search_tsv_update()"
    )

    # Partial indexes: retrieval always filters on status = 'active', so only active rows are indexed.
    op.create_index(
        "ix_jobs_search_tsv_gin",
        "jobs",
        ["search_tsv"],
        postgresql_using="gin",
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_jobs_embedding_hnsw",
        "jobs",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_jobs_status_work_mode_employment_type",
        "jobs",
        ["status", "work_mode", "employment_type"],
    )
    op.create_index("ix_jobs_company_id", "jobs", ["company_id"])
    op.create_index("ix_jobs_dedup_key", "jobs", ["dedup_key"])


def downgrade() -> None:
    # Extensions are left installed: other objects may depend on them, and the upgrade is idempotent.
    op.execute("DROP TRIGGER IF EXISTS jobs_search_tsv_trg ON jobs")
    op.execute("DROP FUNCTION IF EXISTS jobs_search_tsv_update()")
    op.drop_table("jobs")
    op.drop_table("companies")
