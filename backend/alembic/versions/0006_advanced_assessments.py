"""Create M14 assessment_templates and assessment_submissions tables.

Revision ID: 0006_advanced_assessments
Revises: 0005_universal_competencies
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_advanced_assessments"
down_revision: Union[str, Sequence[str], None] = "0005_universal_competencies"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "assessment_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("assessment_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("rubric_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("max_score", sa.Integer(), nullable=False),
        sa.Column("passing_score", sa.Float(), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("accommodations_json", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_assessment_templates_skill_id"), "assessment_templates", ["skill_id"], unique=False)
    op.create_index(op.f("ix_assessment_templates_assessment_type"), "assessment_templates", ["assessment_type"], unique=False)

    op.create_table(
        "assessment_submissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("template_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=True),
        sa.Column("attachment_url", sa.String(length=500), nullable=True),
        sa.Column("self_check_json", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("score_percent", sa.Float(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("assessment_source", sa.String(length=32), nullable=False),
        sa.Column("reviewer_user_id", sa.Uuid(), nullable=True),
        sa.Column("reviewer_feedback", sa.Text(), nullable=True),
        sa.Column("accommodations_applied_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["reviewer_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["template_id"], ["assessment_templates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_assessment_submissions_user_id"), "assessment_submissions", ["user_id"], unique=False)
    op.create_index(op.f("ix_assessment_submissions_template_id"), "assessment_submissions", ["template_id"], unique=False)
    op.create_index(op.f("ix_assessment_submissions_skill_id"), "assessment_submissions", ["skill_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_assessment_submissions_skill_id"), table_name="assessment_submissions")
    op.drop_index(op.f("ix_assessment_submissions_template_id"), table_name="assessment_submissions")
    op.drop_index(op.f("ix_assessment_submissions_user_id"), table_name="assessment_submissions")
    op.drop_table("assessment_submissions")
    op.drop_index(op.f("ix_assessment_templates_assessment_type"), table_name="assessment_templates")
    op.drop_index(op.f("ix_assessment_templates_skill_id"), table_name="assessment_templates")
    op.drop_table("assessment_templates")
