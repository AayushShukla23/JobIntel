"""Normalize existing CHECK constraint names to a single prefix."""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_single_prefix_checks"
down_revision: str | None = "0002_extraction_evidence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RENAMES = (
    (
        "companies",
        "ck_companies_ck_companies_employer_type",
        "ck_companies_employer_type",
    ),
    (
        "companies",
        "ck_companies_ck_companies_industry_confidence_range",
        "ck_companies_industry_confidence_range",
    ),
    (
        "companies",
        "ck_companies_ck_companies_industry_source",
        "ck_companies_industry_source",
    ),
    (
        "companies",
        "ck_companies_ck_companies_source",
        "ck_companies_source",
    ),
    ("jobs", "ck_jobs_ck_jobs_employment_type", "ck_jobs_employment_type"),
    ("jobs", "ck_jobs_ck_jobs_not_self_canonical", "ck_jobs_not_self_canonical"),
    ("jobs", "ck_jobs_ck_jobs_salary_period", "ck_jobs_salary_period"),
    (
        "jobs",
        "ck_jobs_ck_jobs_salary_requires_evidence",
        "ck_jobs_salary_requires_evidence",
    ),
    ("jobs", "ck_jobs_ck_jobs_seniority", "ck_jobs_seniority"),
    ("jobs", "ck_jobs_ck_jobs_source", "ck_jobs_source"),
    ("jobs", "ck_jobs_ck_jobs_status", "ck_jobs_status"),
    ("jobs", "ck_jobs_ck_jobs_work_mode", "ck_jobs_work_mode"),
)


def upgrade() -> None:
    for table, old_name, new_name in RENAMES:
        op.execute(
            f'ALTER TABLE "{table}" '
            f'RENAME CONSTRAINT "{old_name}" TO "{new_name}"'
        )


def downgrade() -> None:
    for table, old_name, new_name in reversed(RENAMES):
        op.execute(
            f'ALTER TABLE "{table}" '
            f'RENAME CONSTRAINT "{new_name}" TO "{old_name}"'
        )
