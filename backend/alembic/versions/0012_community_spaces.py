"""Create M20 community groups, memberships, posts, peer reviews, and moderation reports.

Revision ID: 0012_community_spaces
Revises: 0011_mentor_faculty_rbac
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0012_community_spaces"
down_revision: Union[str, Sequence[str], None] = "0011_mentor_faculty_rbac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "community_groups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("group_type", sa.String(length=32), nullable=False),
        sa.Column("domain_slug", sa.String(length=80), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_community_groups_slug"), "community_groups", ["slug"], unique=True)
    op.create_index(op.f("ix_community_groups_domain_slug"), "community_groups", ["domain_slug"], unique=False)

    op.create_table(
        "group_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("member_role", sa.String(length=24), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["group_id"], ["community_groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("group_id", "user_id", name="uq_group_membership_pair"),
    )
    op.create_index(op.f("ix_group_memberships_group_id"), "group_memberships", ["group_id"], unique=False)
    op.create_index(op.f("ix_group_memberships_user_id"), "group_memberships", ["user_id"], unique=False)

    op.create_table(
        "discussion_posts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("is_hidden", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["group_id"], ["community_groups.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_discussion_posts_group_id"), "discussion_posts", ["group_id"], unique=False)
    op.create_index(op.f("ix_discussion_posts_author_id"), "discussion_posts", ["author_id"], unique=False)

    op.create_table(
        "peer_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("target_submission_id", sa.Uuid(), nullable=False),
        sa.Column("feedback_text", sa.Text(), nullable=False),
        sa.Column("rubric_score", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("rubric_score >= 1 AND rubric_score <= 5", name="ck_peer_score"),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["group_id"], ["community_groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_submission_id"], ["project_submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_peer_reviews_group_id"), "peer_reviews", ["group_id"], unique=False)
    op.create_index(op.f("ix_peer_reviews_author_id"), "peer_reviews", ["author_id"], unique=False)
    op.create_index(op.f("ix_peer_reviews_target_submission_id"), "peer_reviews", ["target_submission_id"], unique=False)

    op.create_table(
        "moderation_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("reporter_id", sa.Uuid(), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["reporter_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_moderation_reports_reporter_id"), "moderation_reports", ["reporter_id"], unique=False)
    op.create_index(op.f("ix_moderation_reports_status"), "moderation_reports", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_moderation_reports_status"), table_name="moderation_reports")
    op.drop_index(op.f("ix_moderation_reports_reporter_id"), table_name="moderation_reports")
    op.drop_table("moderation_reports")
    op.drop_index(op.f("ix_peer_reviews_target_submission_id"), table_name="peer_reviews")
    op.drop_index(op.f("ix_peer_reviews_author_id"), table_name="peer_reviews")
    op.drop_index(op.f("ix_peer_reviews_group_id"), table_name="peer_reviews")
    op.drop_table("peer_reviews")
    op.drop_index(op.f("ix_discussion_posts_author_id"), table_name="discussion_posts")
    op.drop_index(op.f("ix_discussion_posts_group_id"), table_name="discussion_posts")
    op.drop_table("discussion_posts")
    op.drop_index(op.f("ix_group_memberships_user_id"), table_name="group_memberships")
    op.drop_index(op.f("ix_group_memberships_group_id"), table_name="group_memberships")
    op.drop_table("group_memberships")
    op.drop_index(op.f("ix_community_groups_domain_slug"), table_name="community_groups")
    op.drop_index(op.f("ix_community_groups_slug"), table_name="community_groups")
    op.drop_table("community_groups")
