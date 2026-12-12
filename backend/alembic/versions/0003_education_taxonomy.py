"""Add universal education taxonomy tables, user role, and profile taxonomy foreign keys.

Revision ID: 0003_education_taxonomy
Revises: 0002_domain_schema
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_education_taxonomy"
down_revision: Union[str, Sequence[str], None] = "0002_domain_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "education_domains",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("pathway_type", sa.String(length=32), nullable=False),
        sa.Column("taxonomy_version", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_education_domains_slug"), "education_domains", ["slug"], unique=True)

    op.create_table(
        "disciplines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("domain_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["domain_id"], ["education_domains.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("domain_id", "slug", name="uq_discipline_domain_slug"),
    )
    op.create_index(op.f("ix_disciplines_domain_id"), "disciplines", ["domain_id"], unique=False)
    op.create_index(op.f("ix_disciplines_slug"), "disciplines", ["slug"], unique=False)

    op.create_table(
        "qualifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("level_type", sa.String(length=40), nullable=False),
        sa.Column("duration_years", sa.Integer(), nullable=False),
        sa.Column("pathway_type", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(["discipline_id"], ["disciplines.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("discipline_id", "slug", name="uq_qualification_discipline_slug"),
    )
    op.create_index(op.f("ix_qualifications_discipline_id"), "qualifications", ["discipline_id"], unique=False)
    op.create_index(op.f("ix_qualifications_slug"), "qualifications", ["slug"], unique=False)

    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("institution_variation", sa.String(length=160), nullable=True),
        sa.ForeignKeyConstraint(["discipline_id"], ["disciplines.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("discipline_id", "slug", name="uq_department_discipline_slug"),
    )
    op.create_index(op.f("ix_departments_discipline_id"), "departments", ["discipline_id"], unique=False)
    op.create_index(op.f("ix_departments_slug"), "departments", ["slug"], unique=False)

    op.create_table(
        "specializations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("department_id", "slug", name="uq_specialization_dept_slug"),
    )
    op.create_index(op.f("ix_specializations_department_id"), "specializations", ["department_id"], unique=False)
    op.create_index(op.f("ix_specializations_slug"), "specializations", ["slug"], unique=False)

    op.add_column(
        "users",
        sa.Column("role", sa.String(length=32), server_default="student", nullable=False),
    )
    op.create_index(op.f("ix_users_role"), "users", ["role"], unique=False)

    op.add_column("student_profiles", sa.Column("domain_id", sa.Uuid(), nullable=True))
    op.add_column("student_profiles", sa.Column("discipline_id", sa.Uuid(), nullable=True))
    op.add_column("student_profiles", sa.Column("qualification_id", sa.Uuid(), nullable=True))
    op.add_column("student_profiles", sa.Column("department_id", sa.Uuid(), nullable=True))
    op.add_column("student_profiles", sa.Column("specialization_id", sa.Uuid(), nullable=True))
    op.add_column(
        "student_profiles",
        sa.Column("pathway_type", sa.String(length=32), server_default="academic", nullable=False),
    )
    op.create_index(op.f("ix_student_profiles_domain_id"), "student_profiles", ["domain_id"], unique=False)
    op.create_index(op.f("ix_student_profiles_discipline_id"), "student_profiles", ["discipline_id"], unique=False)
    op.create_index(op.f("ix_student_profiles_qualification_id"), "student_profiles", ["qualification_id"], unique=False)
    op.create_index(op.f("ix_student_profiles_department_id"), "student_profiles", ["department_id"], unique=False)
    op.create_index(op.f("ix_student_profiles_specialization_id"), "student_profiles", ["specialization_id"], unique=False)

    op.create_foreign_key(
        "fk_profile_domain", "student_profiles", "education_domains", ["domain_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        "fk_profile_discipline", "student_profiles", "disciplines", ["discipline_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        "fk_profile_qualification", "student_profiles", "qualifications", ["qualification_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        "fk_profile_department", "student_profiles", "departments", ["department_id"], ["id"], ondelete="SET NULL"
    )
    op.create_foreign_key(
        "fk_profile_specialization", "student_profiles", "specializations", ["specialization_id"], ["id"], ondelete="SET NULL"
    )


def downgrade() -> None:
    op.drop_constraint("fk_profile_specialization", "student_profiles", type_="foreignkey")
    op.drop_constraint("fk_profile_department", "student_profiles", type_="foreignkey")
    op.drop_constraint("fk_profile_qualification", "student_profiles", type_="foreignkey")
    op.drop_constraint("fk_profile_discipline", "student_profiles", type_="foreignkey")
    op.drop_constraint("fk_profile_domain", "student_profiles", type_="foreignkey")

    op.drop_index(op.f("ix_student_profiles_specialization_id"), table_name="student_profiles")
    op.drop_index(op.f("ix_student_profiles_department_id"), table_name="student_profiles")
    op.drop_index(op.f("ix_student_profiles_qualification_id"), table_name="student_profiles")
    op.drop_index(op.f("ix_student_profiles_discipline_id"), table_name="student_profiles")
    op.drop_index(op.f("ix_student_profiles_domain_id"), table_name="student_profiles")
    op.drop_column("student_profiles", "pathway_type")
    op.drop_column("student_profiles", "specialization_id")
    op.drop_column("student_profiles", "department_id")
    op.drop_column("student_profiles", "qualification_id")
    op.drop_column("student_profiles", "discipline_id")
    op.drop_column("student_profiles", "domain_id")

    op.drop_index(op.f("ix_users_role"), table_name="users")
    op.drop_column("users", "role")

    op.drop_index(op.f("ix_specializations_slug"), table_name="specializations")
    op.drop_index(op.f("ix_specializations_department_id"), table_name="specializations")
    op.drop_table("specializations")

    op.drop_index(op.f("ix_departments_slug"), table_name="departments")
    op.drop_index(op.f("ix_departments_discipline_id"), table_name="departments")
    op.drop_table("departments")

    op.drop_index(op.f("ix_qualifications_slug"), table_name="qualifications")
    op.drop_index(op.f("ix_qualifications_discipline_id"), table_name="qualifications")
    op.drop_table("qualifications")

    op.drop_index(op.f("ix_disciplines_slug"), table_name="disciplines")
    op.drop_index(op.f("ix_disciplines_domain_id"), table_name="disciplines")
    op.drop_table("disciplines")

    op.drop_index(op.f("ix_education_domains_slug"), table_name="education_domains")
    op.drop_table("education_domains")
