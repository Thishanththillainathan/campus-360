"""Create M17 lab_projects and project_submissions tables.

Revision ID: 0009_projects_lab
Revises: 0008_learning_preferences
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0009_projects_lab"
down_revision: Union[str, Sequence[str], None] = "0008_learning_preferences"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "lab_projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("domain_id", sa.Uuid(), nullable=True),
        sa.Column("discipline_name", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("project_type", sa.String(length=40), nullable=False),
        sa.Column("difficulty", sa.String(length=24), nullable=False),
        sa.Column("objectives_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("deliverables_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("rubric_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("required_skills_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("prerequisites_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("evidence_requirements", sa.Text(), nullable=False),
        sa.Column("estimated_hours", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["domain_id"], ["education_domains.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_lab_projects_slug"), "lab_projects", ["slug"], unique=True)
    op.create_index(op.f("ix_lab_projects_domain_id"), "lab_projects", ["domain_id"], unique=False)
    op.create_index(op.f("ix_lab_projects_project_type"), "lab_projects", ["project_type"], unique=False)

    op.create_table(
        "project_submissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("artifact_url", sa.String(length=500), nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("review_feedback", sa.Text(), nullable=True),
        sa.Column("score_percent", sa.Float(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["lab_projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_project_submissions_user_id"), "project_submissions", ["user_id"], unique=False)
    op.create_index(op.f("ix_project_submissions_project_id"), "project_submissions", ["project_id"], unique=False)
    op.create_index(op.f("ix_project_submissions_status"), "project_submissions", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_project_submissions_status"), table_name="project_submissions")
    op.drop_index(op.f("ix_project_submissions_project_id"), table_name="project_submissions")
    op.drop_index(op.f("ix_project_submissions_user_id"), table_name="project_submissions")
    op.drop_table("project_submissions")
    op.drop_index(op.f("ix_lab_projects_project_type"), table_name="lab_projects")
    op.drop_index(op.f("ix_lab_projects_domain_id"), table_name="lab_projects")
    op.drop_index(op.f("ix_lab_projects_slug"), table_name="lab_projects")
    op.drop_table("lab_projects")
