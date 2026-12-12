"""Create M21 global_pathways table.

Revision ID: 0013_global_pathways
Revises: 0012_community_spaces
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0013_global_pathways"
down_revision: Union[str, Sequence[str], None] = "0012_community_spaces"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "global_pathways",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("country_code", sa.String(length=10), nullable=False),
        sa.Column("country_name", sa.String(length=80), nullable=False),
        sa.Column("career_slug", sa.String(length=80), nullable=False),
        sa.Column("pathway_title", sa.String(length=200), nullable=False),
        sa.Column("qualification_summary", sa.Text(), nullable=False),
        sa.Column("licensing_body", sa.String(length=160), nullable=True),
        sa.Column("language_requirements", sa.String(length=200), nullable=False),
        sa.Column("further_education_options", sa.Text(), nullable=False),
        sa.Column("document_checklist_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("is_official_rule", sa.Boolean(), nullable=False),
        sa.Column("disclaimer", sa.Text(), nullable=False),
        sa.Column("source_title", sa.String(length=200), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=False),
        sa.Column("source_type", sa.String(length=48), nullable=False),
        sa.Column("jurisdiction", sa.String(length=80), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_global_pathways_slug"), "global_pathways", ["slug"], unique=True)
    op.create_index(op.f("ix_global_pathways_country_code"), "global_pathways", ["country_code"], unique=False)
    op.create_index(op.f("ix_global_pathways_career_slug"), "global_pathways", ["career_slug"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_global_pathways_career_slug"), table_name="global_pathways")
    op.drop_index(op.f("ix_global_pathways_country_code"), table_name="global_pathways")
    op.drop_index(op.f("ix_global_pathways_slug"), table_name="global_pathways")
    op.drop_table("global_pathways")
