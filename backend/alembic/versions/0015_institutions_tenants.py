"""Create M23 institution multi-tenant tables and users.institution_id link.

Revision ID: 0015_institutions_tenants
Revises: 0014_user_a11y_locale
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0015_institutions_tenants"
down_revision: Union[str, Sequence[str], None] = "0014_user_a11y_locale"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "institutions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("institution_type", sa.String(length=48), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_institutions_slug"), "institutions", ["slug"], unique=True)

    op.create_table(
        "campuses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("institution_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(["institution_id"], ["institutions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_campuses_institution_id"), "campuses", ["institution_id"], unique=False)

    op.create_table(
        "cohorts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("institution_id", sa.Uuid(), nullable=False),
        sa.Column("campus_id", sa.Uuid(), nullable=True),
        sa.Column("department_name", sa.String(length=140), nullable=False),
        sa.Column("program_name", sa.String(length=140), nullable=False),
        sa.Column("batch_year", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.ForeignKeyConstraint(["campus_id"], ["campuses.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["institution_id"], ["institutions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_cohorts_institution_id"), "cohorts", ["institution_id"], unique=False)

    op.create_table(
        "cohort_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cohort_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("member_role", sa.String(length=24), nullable=False),
        sa.ForeignKeyConstraint(["cohort_id"], ["cohorts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cohort_id", "user_id", name="uq_cohort_user_member"),
    )
    op.create_index(op.f("ix_cohort_memberships_cohort_id"), "cohort_memberships", ["cohort_id"], unique=False)
    op.create_index(op.f("ix_cohort_memberships_user_id"), "cohort_memberships", ["user_id"], unique=False)

    op.create_table(
        "institution_career_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("institution_id", sa.Uuid(), nullable=False),
        sa.Column("career_id", sa.Uuid(), nullable=False),
        sa.Column("is_featured", sa.Boolean(), nullable=False),
        sa.Column("custom_notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["career_id"], ["career_paths.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["institution_id"], ["institutions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("institution_id", "career_id", name="uq_inst_career_config"),
    )
    op.create_index(op.f("ix_institution_career_configs_institution_id"), "institution_career_configs", ["institution_id"], unique=False)
    op.create_index(op.f("ix_institution_career_configs_career_id"), "institution_career_configs", ["career_id"], unique=False)

    op.add_column("users", sa.Column("institution_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_users_institution_id"), "users", ["institution_id"], unique=False)
    op.create_foreign_key(
        "fk_users_institution", "users", "institutions", ["institution_id"], ["id"], ondelete="SET NULL"
    )


def downgrade() -> None:
    op.drop_constraint("fk_users_institution", "users", type_="foreignkey")
    op.drop_index(op.f("ix_users_institution_id"), table_name="users")
    op.drop_column("users", "institution_id")

    op.drop_index(op.f("ix_institution_career_configs_career_id"), table_name="institution_career_configs")
    op.drop_index(op.f("ix_institution_career_configs_institution_id"), table_name="institution_career_configs")
    op.drop_table("institution_career_configs")
    op.drop_index(op.f("ix_cohort_memberships_user_id"), table_name="cohort_memberships")
    op.drop_index(op.f("ix_cohort_memberships_cohort_id"), table_name="cohort_memberships")
    op.drop_table("cohort_memberships")
    op.drop_index(op.f("ix_cohorts_institution_id"), table_name="cohorts")
    op.drop_table("cohorts")
    op.drop_index(op.f("ix_campuses_institution_id"), table_name="campuses")
    op.drop_table("campuses")
    op.drop_index(op.f("ix_institutions_slug"), table_name="institutions")
    op.drop_table("institutions")
