
"""add extraction evidence columns and constraints

Revision ID: 0002_extraction_evidence
Revises: 0001_initial_schema
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_extraction_evidence"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "jobs",
        sa.Column("work_mode_evidence", sa.Text(), nullable=True),
    )
    op.add_column(
        "jobs",
        sa.Column("employment_type_evidence", sa.Text(), nullable=True),
    )
    op.add_column(
        "jobs",
        sa.Column("seniority_evidence", sa.Text(), nullable=True),
    )

    op.create_check_constraint(
        op.f("ck_jobs_work_mode_evidence_biconditional"),
        "jobs",
        "(work_mode = 'unknown') = (work_mode_evidence IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_jobs_employment_type_evidence_biconditional"),
        "jobs",
        "(employment_type = 'unknown') = (employment_type_evidence IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_jobs_seniority_evidence_biconditional"),
        "jobs",
        "(seniority = 'unknown') = (seniority_evidence IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_jobs_experience_evidence_biconditional"),
        "jobs",
        "(min_years_experience IS NULL) = (experience_evidence IS NULL)",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        op.f("ck_jobs_experience_evidence_biconditional"),
        "jobs",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_jobs_seniority_evidence_biconditional"),
        "jobs",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_jobs_employment_type_evidence_biconditional"),
        "jobs",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_jobs_work_mode_evidence_biconditional"),
        "jobs",
        type_="check",
    )

    op.drop_column("jobs", "seniority_evidence")
    op.drop_column("jobs", "employment_type_evidence")
    op.drop_column("jobs", "work_mode_evidence")
