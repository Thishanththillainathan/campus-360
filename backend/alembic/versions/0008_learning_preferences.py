"""Create M16 learning_preferences and revision_reviews tables.

Revision ID: 0008_learning_preferences
Revises: 0007_multi_career_goals
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0008_learning_preferences"
down_revision: Union[str, Sequence[str], None] = "0007_multi_career_goals"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "learning_preferences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("preferred_modality", sa.String(length=32), nullable=False),
        sa.Column("session_length_minutes", sa.Integer(), nullable=False),
        sa.Column("study_days_json", sa.JSON(), nullable=False),
        sa.Column("revision_interval_days", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_learning_preferences_user_id"), "learning_preferences", ["user_id"], unique=True)

    op.create_table(
        "revision_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_review_due", sa.DateTime(timezone=True), nullable=False),
        sa.Column("review_count", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_revision_reviews_user_id"), "revision_reviews", ["user_id"], unique=False)
    op.create_index(op.f("ix_revision_reviews_skill_id"), "revision_reviews", ["skill_id"], unique=False)
    op.create_index(op.f("ix_revision_reviews_next_review_due"), "revision_reviews", ["next_review_due"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_revision_reviews_next_review_due"), table_name="revision_reviews")
    op.drop_index(op.f("ix_revision_reviews_skill_id"), table_name="revision_reviews")
    op.drop_index(op.f("ix_revision_reviews_user_id"), table_name="revision_reviews")
    op.drop_table("revision_reviews")
    op.drop_index(op.f("ix_learning_preferences_user_id"), table_name="learning_preferences")
    op.drop_table("learning_preferences")
