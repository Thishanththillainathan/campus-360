"""Add M13 universal competency metadata and provenance fields to skills.

Revision ID: 0005_universal_competencies
Revises: 0004_career_intelligence
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_universal_competencies"
down_revision: Union[str, Sequence[str], None] = "0004_career_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "skills",
        sa.Column("competency_family", sa.String(length=64), server_default="technical", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("learning_outcomes_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("assessment_methods_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("evidence_types_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("recommended_resources_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("verification_rules_json", sa.JSON(), server_default="{}", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("content_version", sa.String(length=32), server_default="v1.0", nullable=False),
    )
    op.add_column("skills", sa.Column("source_title", sa.String(length=200), nullable=True))
    op.add_column("skills", sa.Column("source_url", sa.String(length=500), nullable=True))
    op.add_column(
        "skills",
        sa.Column("source_type", sa.String(length=48), server_default="official_docs", nullable=False),
    )
    op.add_column(
        "skills",
        sa.Column("verification_status", sa.String(length=32), server_default="verified", nullable=False),
    )
    op.add_column("skills", sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True))

    op.create_index(op.f("ix_skills_competency_family"), "skills", ["competency_family"], unique=False)
    op.create_index(op.f("ix_skills_verification_status"), "skills", ["verification_status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_skills_verification_status"), table_name="skills")
    op.drop_index(op.f("ix_skills_competency_family"), table_name="skills")

    for col in [
        "last_reviewed_at",
        "verification_status",
        "source_type",
        "source_url",
        "source_title",
        "content_version",
        "verification_rules_json",
        "recommended_resources_json",
        "evidence_types_json",
        "assessment_methods_json",
        "learning_outcomes_json",
        "competency_family",
    ]:
        op.drop_column("skills", col)
