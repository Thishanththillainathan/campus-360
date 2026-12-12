from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CareerPath(Base):
    __tablename__ = "career_paths"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    target_role_summary: Mapped[str] = mapped_column(Text, nullable=False)
    framework_version: Mapped[str] = mapped_column(String(32), default="v1.0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    # M12 Career Intelligence extensions (backward-compatible nullable/defaulted)
    domain_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("education_domains.id", ondelete="SET NULL"), index=True, nullable=True
    )
    discipline_slug: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)
    related_disciplines_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    relevant_qualifications_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    entry_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    tools_technologies_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    practical_expectations: Mapped[str | None] = mapped_column(Text, nullable=True)
    typical_responsibilities_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    industry_sectors_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    further_education_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    alternative_careers_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    official_references_json: Mapped[list[dict]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    source_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_type: Mapped[str] = mapped_column(
        String(48), default="official_docs", server_default="official_docs", nullable=False
    )
    jurisdiction: Mapped[str] = mapped_column(
        String(64), default="India / Global", server_default="India / Global", nullable=False
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), default="verified", server_default="verified", index=True, nullable=False
    )
    reviewer: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_review_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    regulated_disclaimer: Mapped[str | None] = mapped_column(Text, nullable=True)
    certifications_json: Mapped[list[dict]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    internship_expectations: Mapped[str | None] = mapped_column(Text, nullable=True)
    progression_pathways_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )

    requirements: Mapped[list["CareerRequirement"]] = relationship(
        back_populates="career",
        cascade="all, delete-orphan",
    )
    roles: Mapped[list["CareerRole"]] = relationship(
        back_populates="career",
        cascade="all, delete-orphan",
    )


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    # M13 Universal Competency Database extensions
    competency_family: Mapped[str] = mapped_column(
        String(64), default="technical", server_default="technical", index=True, nullable=False
    )
    learning_outcomes_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    assessment_methods_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    evidence_types_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    recommended_resources_json: Mapped[list[dict]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    verification_rules_json: Mapped[dict] = mapped_column(
        JSON, default=dict, server_default="{}", nullable=False
    )
    content_version: Mapped[str] = mapped_column(
        String(32), default="v1.0", server_default="v1.0", nullable=False
    )
    source_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_type: Mapped[str] = mapped_column(
        String(48), default="official_docs", server_default="official_docs", nullable=False
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), default="verified", server_default="verified", index=True, nullable=False
    )
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    career_requirements: Mapped[list["CareerRequirement"]] = relationship(
        back_populates="skill",
        cascade="all, delete-orphan",
    )


class CareerRole(Base):
    __tablename__ = "career_roles"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    career_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("career_paths.id", ondelete="CASCADE"), index=True, nullable=False
    )
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    seniority_tier: Mapped[str] = mapped_column(String(32), default="entry", index=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    typical_skills_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    career_progression_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    industry_sectors_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    source_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="verified", server_default="verified", nullable=False
    )
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    career: Mapped[CareerPath] = relationship(back_populates="roles")


class CertificationRecord(Base):
    __tablename__ = "certifications"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    issuing_body: Mapped[str] = mapped_column(String(180), nullable=False)
    domain_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("education_domains.id", ondelete="SET NULL"), index=True, nullable=True
    )
    discipline_slug: Mapped[str | None] = mapped_column(String(100), nullable=True)
    career_slug: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    jurisdiction: Mapped[str] = mapped_column(String(64), default="India / Global", nullable=False)
    level_type: Mapped[str] = mapped_column(String(40), default="professional", nullable=False)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="verified", server_default="verified", nullable=False
    )
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class CareerRequirement(Base):
    __tablename__ = "career_requirements"
    __table_args__ = (
        UniqueConstraint("career_id", "skill_id", name="uq_career_requirement_career_skill"),
        CheckConstraint("required_level >= 1 AND required_level <= 4", name="ck_req_level"),
        CheckConstraint("importance_weight >= 1 AND importance_weight <= 3", name="ck_req_weight"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    career_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("career_paths.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    required_level: Mapped[int] = mapped_column(Integer, nullable=False)
    importance_weight: Mapped[int] = mapped_column(Integer, nullable=False)
    is_optional: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )

    career: Mapped[CareerPath] = relationship(back_populates="requirements")
    skill: Mapped[Skill] = relationship(back_populates="career_requirements")


class SkillPrerequisite(Base):
    __tablename__ = "skill_prerequisites"
    __table_args__ = (
        UniqueConstraint(
            "skill_id", "prerequisite_skill_id", name="uq_skill_prereq_pair"
        ),
        CheckConstraint("skill_id != prerequisite_skill_id", name="ck_skill_prereq_no_self"),
        CheckConstraint("min_level >= 1 AND min_level <= 4", name="ck_skill_prereq_min_level"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    prerequisite_skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    min_level: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
