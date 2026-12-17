from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Opportunity(Base):
    """Centralized opportunity listing managed by platform/institution admins."""

    __tablename__ = "opportunities"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'expired', 'archived')", name="ck_opportunity_status"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    organizer: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility: Mapped[str] = mapped_column(Text, default="", server_default="", nullable=False)
    min_academic_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_academic_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    eligible_departments_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    min_readiness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    recommended_career_slugs_json: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]", nullable=False
    )
    location: Mapped[str] = mapped_column(
        String(160), default="Remote / India", server_default="Remote / India", nullable=False
    )
    application_url: Mapped[str] = mapped_column(String(500), nullable=False)
    deadline: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), default="active", server_default="active", index=True, nullable=False
    )
    created_by: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class OpportunityBookmark(Base):
    """Student bookmark for an opportunity."""

    __tablename__ = "opportunity_bookmarks"
    __table_args__ = (
        UniqueConstraint("user_id", "opportunity_id", name="uq_opportunity_bookmark_pair"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    opportunity_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("opportunities.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class OpportunityApplication(Base):
    """Student application tracking for a specific opportunity."""

    __tablename__ = "opportunity_applications"
    __table_args__ = (
        UniqueConstraint("user_id", "opportunity_id", name="uq_opportunity_application_pair"),
        CheckConstraint(
            "status IN ('SAVED', 'APPLIED', 'SHORTLISTED', 'SELECTED', 'REJECTED', 'WITHDRAWN')",
            name="ck_opportunity_application_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    opportunity_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("opportunities.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(24), default="APPLIED", server_default="APPLIED", index=True, nullable=False
    )
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
