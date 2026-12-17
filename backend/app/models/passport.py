from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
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


class SkillPassport(Base):
    """Unified Digital Skill Passport for a student."""

    __tablename__ = "skill_passports"
    __table_args__ = (
        CheckConstraint("visibility IN ('public', 'private')", name="ck_passport_visibility"),
        CheckConstraint(
            "academic_year IS NULL OR (academic_year >= 1 AND academic_year <= 6)",
            name="ck_passport_academic_year",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    visibility: Mapped[str] = mapped_column(
        String(16), default="private", server_default="private", index=True, nullable=False
    )
    headline: Mapped[str] = mapped_column(String(200), default="", server_default="", nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", server_default="", nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    university: Mapped[str | None] = mapped_column(String(200), nullable=True)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    academic_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    career_interests: Mapped[str | None] = mapped_column(Text, nullable=True)
    technical_interests: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PassportSkill(Base):
    """Skill entry linked to a student's Digital Skill Passport."""

    __tablename__ = "passport_skills"
    __table_args__ = (
        UniqueConstraint("passport_id", "skill_id", name="uq_passport_skill_pair"),
        CheckConstraint(
            "competency_level >= 0 AND competency_level <= 4", name="ck_passport_skill_level"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    passport_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("skill_passports.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    competency_level: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source: Mapped[str] = mapped_column(
        String(32), default="assessment", server_default="assessment", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class Certificate(Base):
    """Student earned certificate record attached to their Digital Skill Passport."""

    __tablename__ = "certificates"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('pending', 'verified', 'rejected', 'revoked')",
            name="ck_certificate_verification_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    issuer: Mapped[str] = mapped_column(String(180), nullable=False)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expires_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    credential_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(24), default="pending", server_default="pending", index=True, nullable=False
    )
    review_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PassportEvidence(Base):
    """Curated link between a student's Skill Passport and verified/submitted SkillEvidence."""

    __tablename__ = "passport_evidence"
    __table_args__ = (
        UniqueConstraint("user_id", "evidence_id", name="uq_passport_evidence_user_ev"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    evidence_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("skill_evidence.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
