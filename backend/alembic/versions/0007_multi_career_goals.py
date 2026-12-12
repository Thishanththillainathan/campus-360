"""Create M15 student_career_goals table.

Revision ID: 0007_multi_career_goals
Revises: 0006_advanced_assessments
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_multi_career_goals"
down_revision: Union[str, Sequence[str], None] = "0006_advanced_assessments"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "student_career_goals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_id", sa.Uuid(), nullable=False),
        sa.Column("priority_rank", sa.Integer(), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("priority_rank >= 1 AND priority_rank <= 3", name="ck_goal_priority_rank"),
        sa.ForeignKeyConstraint(["career_id"], ["career_paths.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "career_id", name="uq_student_career_goal"),
    )
    op.create_index(op.f("ix_student_career_goals_user_id"), "student_career_goals", ["user_id"], unique=False)
    op.create_index(op.f("ix_student_career_goals_career_id"), "student_career_goals", ["career_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_student_career_goals_career_id"), table_name="student_career_goals")
    op.drop_index(op.f("ix_student_career_goals_user_id"), table_name="student_career_goals")
    op.drop_table("student_career_goals")
