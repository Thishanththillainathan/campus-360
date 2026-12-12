"""Add M12 career intelligence metadata and optional requirements support.

Revision ID: 0004_career_intelligence
Revises: 0003_education_taxonomy
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_career_intelligence"
down_revision: Union[str, Sequence[str], None] = "0003_education_taxonomy"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("career_paths", sa.Column("domain_id", sa.Uuid(), nullable=True))
    op.add_column(
        "career_paths",
        sa.Column("related_disciplines_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("relevant_qualifications_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column("career_paths", sa.Column("entry_requirements", sa.Text(), nullable=True))
    op.add_column(
        "career_paths",
        sa.Column("tools_technologies_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column("career_paths", sa.Column("practical_expectations", sa.Text(), nullable=True))
    op.add_column(
        "career_paths",
        sa.Column("typical_responsibilities_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("industry_sectors_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("further_education_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("alternative_careers_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("official_references_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column("career_paths", sa.Column("source_title", sa.String(length=200), nullable=True))
    op.add_column("career_paths", sa.Column("source_url", sa.String(length=500), nullable=True))
    op.add_column(
        "career_paths",
        sa.Column("source_type", sa.String(length=48), server_default="official_docs", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("jurisdiction", sa.String(length=64), server_default="India / Global", nullable=False),
    )
    op.add_column(
        "career_paths",
        sa.Column("verification_status", sa.String(length=32), server_default="verified", nullable=False),
    )
    op.add_column("career_paths", sa.Column("reviewer", sa.String(length=120), nullable=True))
    op.add_column("career_paths", sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("career_paths", sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("career_paths", sa.Column("regulated_disclaimer", sa.Text(), nullable=True))

    op.create_index(op.f("ix_career_paths_domain_id"), "career_paths", ["domain_id"], unique=False)
    op.create_index(
        op.f("ix_career_paths_verification_status"),
        "career_paths",
        ["verification_status"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_career_domain",
        "career_paths",
        "education_domains",
        ["domain_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column(
        "career_requirements",
        sa.Column("is_optional", sa.Boolean(), server_default="false", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("career_requirements", "is_optional")
    op.drop_constraint("fk_career_domain", "career_paths", type_="foreignkey")
    op.drop_index(op.f("ix_career_paths_verification_status"), table_name="career_paths")
    op.drop_index(op.f("ix_career_paths_domain_id"), table_name="career_paths")

    for col in [
        "regulated_disclaimer",
        "next_review_at",
        "last_reviewed_at",
        "reviewer",
        "verification_status",
        "jurisdiction",
        "source_type",
        "source_url",
        "source_title",
        "official_references_json",
        "alternative_careers_json",
        "further_education_json",
        "industry_sectors_json",
        "typical_responsibilities_json",
        "practical_expectations",
        "tools_technologies_json",
        "entry_requirements",
        "relevant_qualifications_json",
        "related_disciplines_json",
        "domain_id",
    ]:
        op.drop_column("career_paths", col)
