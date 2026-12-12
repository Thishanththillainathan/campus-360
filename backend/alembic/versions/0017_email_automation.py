"""Add email verification columns, email_action_tokens, email_outbox, and scheduler_leases.

Revision ID: 0017_email_automation
Revises: 0016_complete_hierarchy
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0017_email_automation"
down_revision: Union[str, Sequence[str], None] = "0016_complete_hierarchy"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_verified", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "email_action_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_email_action_tokens_expires_at"), "email_action_tokens", ["expires_at"], unique=False)
    op.create_index(op.f("ix_email_action_tokens_purpose"), "email_action_tokens", ["purpose"], unique=False)
    op.create_index(op.f("ix_email_action_tokens_token_hash"), "email_action_tokens", ["token_hash"], unique=True)
    op.create_index(op.f("ix_email_action_tokens_user_id"), "email_action_tokens", ["user_id"], unique=False)

    op.create_table(
        "email_outbox",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=180), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("recipient_user_id", sa.Uuid(), nullable=True),
        sa.Column("recipient_email", sa.String(length=255), nullable=False),
        sa.Column("institution_id", sa.Uuid(), nullable=True),
        sa.Column("subject", sa.String(length=240), nullable=False),
        sa.Column("html_body", sa.Text(), nullable=False),
        sa.Column("text_body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), server_default="pending", nullable=False),
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default="3", nullable=False),
        sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_message_id", sa.String(length=160), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["institution_id"], ["institutions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_email_outbox_created_at"), "email_outbox", ["created_at"], unique=False)
    op.create_index(op.f("ix_email_outbox_event_type"), "email_outbox", ["event_type"], unique=False)
    op.create_index(op.f("ix_email_outbox_idempotency_key"), "email_outbox", ["idempotency_key"], unique=True)
    op.create_index(op.f("ix_email_outbox_institution_id"), "email_outbox", ["institution_id"], unique=False)
    op.create_index(op.f("ix_email_outbox_next_retry_at"), "email_outbox", ["next_retry_at"], unique=False)
    op.create_index(op.f("ix_email_outbox_recipient_email"), "email_outbox", ["recipient_email"], unique=False)
    op.create_index(op.f("ix_email_outbox_recipient_user_id"), "email_outbox", ["recipient_user_id"], unique=False)
    op.create_index(op.f("ix_email_outbox_status"), "email_outbox", ["status"], unique=False)

    op.create_table(
        "scheduler_leases",
        sa.Column("job_name", sa.String(length=80), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_by", sa.String(length=120), nullable=False),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("job_name"),
    )


def downgrade() -> None:
    op.drop_table("scheduler_leases")
    op.drop_index(op.f("ix_email_outbox_status"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_recipient_user_id"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_recipient_email"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_next_retry_at"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_institution_id"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_idempotency_key"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_event_type"), table_name="email_outbox")
    op.drop_index(op.f("ix_email_outbox_created_at"), table_name="email_outbox")
    op.drop_table("email_outbox")
    op.drop_index(op.f("ix_email_action_tokens_user_id"), table_name="email_action_tokens")
    op.drop_index(op.f("ix_email_action_tokens_token_hash"), table_name="email_action_tokens")
    op.drop_index(op.f("ix_email_action_tokens_purpose"), table_name="email_action_tokens")
    op.drop_index(op.f("ix_email_action_tokens_expires_at"), table_name="email_action_tokens")
    op.drop_table("email_action_tokens")
    op.drop_column("users", "email_verified_at")
    op.drop_column("users", "email_verified")
