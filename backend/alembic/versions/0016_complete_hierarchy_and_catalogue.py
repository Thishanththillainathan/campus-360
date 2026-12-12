"""Create complete 10-domain hierarchy tables (fields, roles, certifications, aliases, equivalences, curricula).

Revision ID: 0016_complete_hierarchy
Revises: 0015_institutions_tenants
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0016_complete_hierarchy"
down_revision: Union[str, Sequence[str], None] = "0015_institutions_tenants"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "domain_fields",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("domain_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["domain_id"], ["education_domains.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("domain_id", "slug", name="uq_domain_field_slug"),
    )
    op.create_index(op.f("ix_domain_fields_domain_id"), "domain_fields", ["domain_id"], unique=False)
    op.create_index(op.f("ix_domain_fields_slug"), "domain_fields", ["slug"], unique=False)

    op.add_column("disciplines", sa.Column("field_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_disciplines_field_id"), "disciplines", ["field_id"], unique=False)
    op.create_foreign_key(
        "fk_disciplines_field",
        "disciplines",
        "domain_fields",
        ["field_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "discipline_aliases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("alias_name", sa.String(length=160), nullable=False),
        sa.Column("country_code", sa.String(length=8), nullable=False),
        sa.Column("system_tag", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["discipline_id"], ["disciplines.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("discipline_id", "alias_name", "country_code", name="uq_disc_alias_country"),
    )
    op.create_index(
        op.f("ix_discipline_aliases_alias_name"), "discipline_aliases", ["alias_name"], unique=False
    )
    op.create_index(
        op.f("ix_discipline_aliases_discipline_id"),
        "discipline_aliases",
        ["discipline_id"],
        unique=False,
    )

    op.create_table(
        "qualification_equivalences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("qualification_slug", sa.String(length=100), nullable=False),
        sa.Column("country_code", sa.String(length=8), nullable=False),
        sa.Column("country_name", sa.String(length=80), nullable=False),
        sa.Column("local_title", sa.String(length=160), nullable=False),
        sa.Column("accreditation_body", sa.String(length=160), nullable=False),
        sa.Column("equivalence_note", sa.Text(), nullable=False),
        sa.Column("official_source_url", sa.String(length=500), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("qualification_slug", "country_code", name="uq_qual_country_eq"),
    )
    op.create_index(
        op.f("ix_qualification_equivalences_country_code"),
        "qualification_equivalences",
        ["country_code"],
        unique=False,
    )
    op.create_index(
        op.f("ix_qualification_equivalences_qualification_slug"),
        "qualification_equivalences",
        ["qualification_slug"],
        unique=False,
    )

    op.add_column("career_paths", sa.Column("discipline_slug", sa.String(length=100), nullable=True))
    op.create_index(
        op.f("ix_career_paths_discipline_slug"), "career_paths", ["discipline_slug"], unique=False
    )
    op.add_column(
        "career_paths",
        sa.Column("certifications_json", sa.JSON(), server_default="[]", nullable=False),
    )
    op.add_column("career_paths", sa.Column("internship_expectations", sa.Text(), nullable=True))
    op.add_column(
        "career_paths",
        sa.Column("progression_pathways_json", sa.JSON(), server_default="[]", nullable=False),
    )

    op.create_table(
        "career_roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("career_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("seniority_tier", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("typical_skills_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("career_progression_note", sa.Text(), nullable=False),
        sa.Column("industry_sectors_json", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("source_title", sa.String(length=200), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("verification_status", sa.String(length=32), server_default="verified", nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["career_id"], ["career_paths.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_career_roles_career_id"), "career_roles", ["career_id"], unique=False)
    op.create_index(op.f("ix_career_roles_seniority_tier"), "career_roles", ["seniority_tier"], unique=False)
    op.create_index(op.f("ix_career_roles_slug"), "career_roles", ["slug"], unique=True)

    op.create_table(
        "certifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("issuing_body", sa.String(length=180), nullable=False),
        sa.Column("domain_id", sa.Uuid(), nullable=True),
        sa.Column("discipline_slug", sa.String(length=100), nullable=True),
        sa.Column("career_slug", sa.String(length=80), nullable=True),
        sa.Column("jurisdiction", sa.String(length=64), nullable=False),
        sa.Column("level_type", sa.String(length=40), nullable=False),
        sa.Column("official_url", sa.String(length=500), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.String(length=32), server_default="verified", nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["domain_id"], ["education_domains.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_certifications_career_slug"), "certifications", ["career_slug"], unique=False)
    op.create_index(op.f("ix_certifications_domain_id"), "certifications", ["domain_id"], unique=False)
    op.create_index(op.f("ix_certifications_slug"), "certifications", ["slug"], unique=True)

    op.create_table(
        "institution_curriculum_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("institution_id", sa.Uuid(), nullable=False),
        sa.Column("custom_degree_name", sa.String(length=160), nullable=False),
        sa.Column("custom_department_name", sa.String(length=160), nullable=False),
        sa.Column("mapped_discipline_id", sa.Uuid(), nullable=True),
        sa.Column("mapped_career_slug", sa.String(length=80), nullable=True),
        sa.Column("curriculum_notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["institution_id"], ["institutions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["mapped_discipline_id"], ["disciplines.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "institution_id",
            "custom_degree_name",
            "custom_department_name",
            name="uq_inst_custom_curriculum",
        ),
    )
    op.create_index(
        op.f("ix_institution_curriculum_configs_institution_id"),
        "institution_curriculum_configs",
        ["institution_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_institution_curriculum_configs_institution_id"),
        table_name="institution_curriculum_configs",
    )
    op.drop_table("institution_curriculum_configs")
    op.drop_index(op.f("ix_certifications_slug"), table_name="certifications")
    op.drop_index(op.f("ix_certifications_domain_id"), table_name="certifications")
    op.drop_index(op.f("ix_certifications_career_slug"), table_name="certifications")
    op.drop_table("certifications")
    op.drop_index(op.f("ix_career_roles_slug"), table_name="career_roles")
    op.drop_index(op.f("ix_career_roles_seniority_tier"), table_name="career_roles")
    op.drop_index(op.f("ix_career_roles_career_id"), table_name="career_roles")
    op.drop_table("career_roles")
    op.drop_column("career_paths", "progression_pathways_json")
    op.drop_column("career_paths", "internship_expectations")
    op.drop_column("career_paths", "certifications_json")
    op.drop_index(op.f("ix_career_paths_discipline_slug"), table_name="career_paths")
    op.drop_column("career_paths", "discipline_slug")
    op.drop_index(
        op.f("ix_qualification_equivalences_qualification_slug"),
        table_name="qualification_equivalences",
    )
    op.drop_index(
        op.f("ix_qualification_equivalences_country_code"),
        table_name="qualification_equivalences",
    )
    op.drop_table("qualification_equivalences")
    op.drop_index(op.f("ix_discipline_aliases_discipline_id"), table_name="discipline_aliases")
    op.drop_index(op.f("ix_discipline_aliases_alias_name"), table_name="discipline_aliases")
    op.drop_table("discipline_aliases")
    op.drop_constraint("fk_disciplines_field", "disciplines", type_="foreignkey")
    op.drop_index(op.f("ix_disciplines_field_id"), table_name="disciplines")
    op.drop_column("disciplines", "field_id")
    op.drop_index(op.f("ix_domain_fields_slug"), table_name="domain_fields")
    op.drop_index(op.f("ix_domain_fields_domain_id"), table_name="domain_fields")
    op.drop_table("domain_fields")
