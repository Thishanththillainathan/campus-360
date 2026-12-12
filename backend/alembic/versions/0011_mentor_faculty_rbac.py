"""Create M19 mentor_profiles, mentor_relationships, mentorship_sessions, and audit_logs tables.

Revision ID: 0011_mentor_faculty_rbac
Revises: 0010_placement_readiness
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0011_mentor_faculty_rbac"
down_revision: Union[str, Sequence[str], None] = "0010_placement_readiness"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mentor_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("headline", sa.String(length=200), nullable=False),
        sa.Column("expertise_domains_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("disciplines_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("bio", sa.Text(), nullable=False),
        sa.Column("availability_note", sa.String(length=200), nullable=False),
        sa.Column("is_accepting_requests", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_mentor_profiles_user_id"), "mentor_profiles", ["user_id"], unique=True)

    op.create_table(
        "mentor_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("mentor_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("consent_granted", sa.Boolean(), nullable=False),
        sa.Column("consent_granted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["mentor_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", "mentor_id", name="uq_mentor_student_pair"),
    )
    op.create_index(op.f("ix_mentor_relationships_student_id"), "mentor_relationships", ["student_id"], unique=False)
    op.create_index(op.f("ix_mentor_relationships_mentor_id"), "mentor_relationships", ["mentor_id"], unique=False)
    op.create_index(op.f("ix_mentor_relationships_status"), "mentor_relationships", ["status"], unique=False)

    op.create_table(
        "mentorship_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("relationship_id", sa.Uuid(), nullable=False),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("topic", sa.String(length=200), nullable=False),
        sa.Column("feedback_notes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["relationship_id"], ["mentor_relationships.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_mentorship_sessions_relationship_id"), "mentorship_sessions", ["relationship_id"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=80), nullable=False),
        sa.Column("institution_id", sa.Uuid(), nullable=True),
        sa.Column("details_json", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_logs_actor_user_id"), "audit_logs", ["actor_user_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_action"), "audit_logs", ["action"], unique=False)
    op.create_index(op.f("ix_audit_logs_institution_id"), "audit_logs", ["institution_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_created_at"), "audit_logs", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_audit_logs_created_at"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_institution_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_action"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_actor_user_id"), table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index(op.f("ix_mentorship_sessions_relationship_id"), table_name="mentorship_sessions")
    op.drop_table("mentorship_sessions")
    op.drop_index(op.f("ix_mentor_relationships_status"), table_name="mentor_relationships")
    op.drop_index(op.f("ix_mentor_relationships_mentor_id"), table_name="mentor_relationships")
    op.drop_index(op.f("ix_mentor_relationships_student_id"), table_name="mentor_relationships")
    op.drop_table("mentor_relationships")
    op.drop_index(op.f("ix_mentor_profiles_user_id"), table_name="mentor_profiles")
    op.drop_table("mentor_profiles")
