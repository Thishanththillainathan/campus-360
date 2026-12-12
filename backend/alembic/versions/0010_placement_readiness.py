"""Create M18 resume_profiles, job_applications, and interview_prompts tables.

Revision ID: 0010_placement_readiness
Revises: 0009_projects_lab
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0010_placement_readiness"
down_revision: Union[str, Sequence[str], None] = "0009_projects_lab"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resume_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("headline", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("education_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("experience_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("achievements_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_resume_profiles_user_id"), "resume_profiles", ["user_id"], unique=True)

    op.create_table(
        "job_applications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("company_name", sa.String(length=160), nullable=False),
        sa.Column("role_title", sa.String(length=160), nullable=False),
        sa.Column("career_slug", sa.String(length=80), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("applied_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_job_applications_user_id"), "job_applications", ["user_id"], unique=False)

    op.create_table(
        "interview_prompts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("domain_slug", sa.String(length=80), nullable=False),
        sa.Column("discipline_name", sa.String(length=120), nullable=False),
        sa.Column("prompt_type", sa.String(length=32), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("guidance", sa.Text(), nullable=False),
        sa.Column("rubric_points_json", sa.JSON(), server_default="[]", nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_interview_prompts_domain_slug"), "interview_prompts", ["domain_slug"], unique=False)
    op.create_index(op.f("ix_interview_prompts_prompt_type"), "interview_prompts", ["prompt_type"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_interview_prompts_prompt_type"), table_name="interview_prompts")
    op.drop_index(op.f("ix_interview_prompts_domain_slug"), table_name="interview_prompts")
    op.drop_table("interview_prompts")
    op.drop_index(op.f("ix_job_applications_user_id"), table_name="job_applications")
    op.drop_table("job_applications")
    op.drop_index(op.f("ix_resume_profiles_user_id"), table_name="resume_profiles")
    op.drop_table("resume_profiles")
