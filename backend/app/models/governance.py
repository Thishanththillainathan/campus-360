from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --- M22: Accessibility & Multilingual Preferences ---
class UserAccessibilityPref(Base):
    __tablename__ = "user_accessibility_prefs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    locale: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    font_scale: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    high_contrast: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reduced_motion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    screen_reader_hints: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


# --- M23: Institution & Administration Platform ---
class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    institution_type: Mapped[str] = mapped_column(String(48), default="university", nullable=False)
    country: Mapped[str] = mapped_column(String(80), default="India", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class Campus(Base):
    __tablename__ = "campuses"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    institution_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    city: Mapped[str] = mapped_column(String(120), default="", nullable=False)


class Cohort(Base):
    __tablename__ = "cohorts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    institution_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    campus_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("campuses.id", ondelete="SET NULL"), nullable=True
    )
    department_name: Mapped[str] = mapped_column(String(140), nullable=False)
    program_name: Mapped[str] = mapped_column(String(140), nullable=False)
    batch_year: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)


class CohortMembership(Base):
    __tablename__ = "cohort_memberships"
    __table_args__ = (UniqueConstraint("cohort_id", "user_id", name="uq_cohort_user_member"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    cohort_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("cohorts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    member_role: Mapped[str] = mapped_column(String(24), default="student", nullable=False)


class InstitutionCareerConfig(Base):
    __tablename__ = "institution_career_configs"
    __table_args__ = (
        UniqueConstraint("institution_id", "career_id", name="uq_inst_career_config"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    institution_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    career_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("career_paths.id", ondelete="CASCADE"), index=True, nullable=False
    )
    is_featured: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    custom_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class InstitutionCurriculumConfig(Base):
    __tablename__ = "institution_curriculum_configs"
    __table_args__ = (
        UniqueConstraint(
            "institution_id",
            "custom_degree_name",
            "custom_department_name",
            name="uq_inst_custom_curriculum",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    institution_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    custom_degree_name: Mapped[str] = mapped_column(String(160), nullable=False)
    custom_department_name: Mapped[str] = mapped_column(String(160), nullable=False)
    mapped_discipline_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("disciplines.id", ondelete="SET NULL"), nullable=True
    )
    mapped_career_slug: Mapped[str | None] = mapped_column(String(80), nullable=True)
    curriculum_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
