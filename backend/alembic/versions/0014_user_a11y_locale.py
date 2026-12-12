"""Create M22 user_accessibility_prefs table.

Revision ID: 0014_user_a11y_locale
Revises: 0013_global_pathways
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0014_user_a11y_locale"
down_revision: Union[str, Sequence[str], None] = "0013_global_pathways"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_accessibility_prefs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column("font_scale", sa.Integer(), nullable=False),
        sa.Column("high_contrast", sa.Boolean(), nullable=False),
        sa.Column("reduced_motion", sa.Boolean(), nullable=False),
        sa.Column("screen_reader_hints", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_user_accessibility_prefs_user_id"), "user_accessibility_prefs", ["user_id"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_user_accessibility_prefs_user_id"), table_name="user_accessibility_prefs")
    op.drop_table("user_accessibility_prefs")
