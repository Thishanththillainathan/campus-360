"""Models for Module 9 (Career Intelligence) and Module 10 (Verified Digital Credentials)."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CareerReadinessConfig(Base):
    """Configurable deterministic weights for Career Readiness Score calculation."""

    __tablename__ = "career_readiness_configs"
    __table_args__ = (
        CheckConstraint("weight_verified_skills >= 0", name="ck_crc_w_skills"),
        CheckConstraint("weight_assessments >= 0", name="ck_crc_w_assess"),
        CheckConstraint("weight_projects >= 0", name="ck_crc_w_projects"),
        CheckConstraint("weight_certificates >= 0", name="ck_crc_w_certs"),
        CheckConstraint("weight_placement >= 0", name="ck_crc_w_place"),
        CheckConstraint("weight_roadmap >= 0", name="ck_crc_w_road"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    config_key: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, default="default")
    weight_verified_skills: Mapped[float] = mapped_column(Float, nullable=False, default=0.35)
    weight_assessments: Mapped[float] = mapped_column(Float, nullable=False, default=0.20)
    weight_projects: Mapped[float] = mapped_column(Float, nullable=False, default=0.15)
    weight_certificates: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    weight_placement: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    weight_roadmap: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    updated_by: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class CareerReadinessSnapshot(Base):
    """Timestamped historical snapshots of student career readiness scores."""

    __tablename__ = "career_readiness_snapshots"
    __table_args__ = (
        CheckConstraint(
            "total_score >= 0 AND total_score <= 100",
            name="ck_crs_total_score",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    career_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("career_paths.id", ondelete="CASCADE"), nullable=False, index=True
    )
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    verified_skills_score: Mapped[float] = mapped_column(Float, nullable=False)
    assessments_score: Mapped[float] = mapped_column(Float, nullable=False)
    projects_score: Mapped[float] = mapped_column(Float, nullable=False)
    certificates_score: Mapped[float] = mapped_column(Float, nullable=False)
    placement_score: Mapped[float] = mapped_column(Float, nullable=False)
    roadmap_score: Mapped[float] = mapped_column(Float, nullable=False)
    breakdown_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    trigger_source: Mapped[str] = mapped_column(String(48), nullable=False, default="manual", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False, index=True)


class CredentialRecord(Base):
    """Unified verifiable digital credential ledger supporting QR public verification and revocation."""

    __tablename__ = "credential_records"
    __table_args__ = (
        CheckConstraint(
            "credential_type IN ('certificate', 'project_evidence', 'achievement', 'passport', 'learning_milestone')",
            name="ck_credential_record_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'verified', 'rejected', 'revoked')",
            name="ck_credential_record_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    credential_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    credential_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    reference_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    issuer_name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending", index=True)
    verification_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    reviewed_by: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class CredentialVerificationLog(Base):
    """Immutable audit log of credential status transitions and public verifications."""

    __tablename__ = "credential_verification_logs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    credential_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("credential_records.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status_before: Mapped[str | None] = mapped_column(String(24), nullable=True)
    status_after: Mapped[str] = mapped_column(String(24), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False, index=True)
