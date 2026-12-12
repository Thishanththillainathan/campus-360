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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EducationDomain(Base):
    __tablename__ = "education_domains"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    pathway_type: Mapped[str] = mapped_column(String(32), default="academic", nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String(32), default="v1.0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    fields: Mapped[list["DomainField"]] = relationship(
        back_populates="domain",
        cascade="all, delete-orphan",
    )
    disciplines: Mapped[list["Discipline"]] = relationship(
        back_populates="domain",
        cascade="all, delete-orphan",
    )


class DomainField(Base):
    __tablename__ = "domain_fields"
    __table_args__ = (
        UniqueConstraint("domain_id", "slug", name="uq_domain_field_slug"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    domain_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("education_domains.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    domain: Mapped[EducationDomain] = relationship(back_populates="fields")
    disciplines: Mapped[list["Discipline"]] = relationship(back_populates="field")


class Discipline(Base):
    __tablename__ = "disciplines"
    __table_args__ = (
        UniqueConstraint("domain_id", "slug", name="uq_discipline_domain_slug"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    domain_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("education_domains.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    field_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("domain_fields.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    slug: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    domain: Mapped[EducationDomain] = relationship(back_populates="disciplines")
    field: Mapped[DomainField | None] = relationship(back_populates="disciplines")
    qualifications: Mapped[list["Qualification"]] = relationship(
        back_populates="discipline",
        cascade="all, delete-orphan",
    )
    departments: Mapped[list["Department"]] = relationship(
        back_populates="discipline",
        cascade="all, delete-orphan",
    )
    aliases: Mapped[list["DisciplineAlias"]] = relationship(
        back_populates="discipline",
        cascade="all, delete-orphan",
    )


class DisciplineAlias(Base):
    __tablename__ = "discipline_aliases"
    __table_args__ = (
        UniqueConstraint(
            "discipline_id", "alias_name", "country_code", name="uq_disc_alias_country"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    discipline_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    alias_name: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    country_code: Mapped[str] = mapped_column(String(8), default="IN", nullable=False)
    system_tag: Mapped[str] = mapped_column(String(64), default="India UGC/AICTE", nullable=False)

    discipline: Mapped[Discipline] = relationship(back_populates="aliases")


class Qualification(Base):
    __tablename__ = "qualifications"
    __table_args__ = (
        UniqueConstraint("discipline_id", "slug", name="uq_qualification_discipline_slug"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    discipline_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    level_type: Mapped[str] = mapped_column(String(40), default="undergraduate", nullable=False)
    duration_years: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    pathway_type: Mapped[str] = mapped_column(String(32), default="academic", nullable=False)

    discipline: Mapped[Discipline] = relationship(back_populates="qualifications")


class QualificationEquivalence(Base):
    __tablename__ = "qualification_equivalences"
    __table_args__ = (
        UniqueConstraint("qualification_slug", "country_code", name="uq_qual_country_eq"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    qualification_slug: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    country_code: Mapped[str] = mapped_column(String(8), index=True, nullable=False)
    country_name: Mapped[str] = mapped_column(String(80), nullable=False)
    local_title: Mapped[str] = mapped_column(String(160), nullable=False)
    accreditation_body: Mapped[str] = mapped_column(String(160), nullable=False)
    equivalence_note: Mapped[str] = mapped_column(Text, nullable=False)
    official_source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="verified", nullable=False)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Department(Base):
    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("discipline_id", "slug", name="uq_department_discipline_slug"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    discipline_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    institution_variation: Mapped[str | None] = mapped_column(String(160), nullable=True)

    discipline: Mapped[Discipline] = relationship(back_populates="departments")
    specializations: Mapped[list["Specialization"]] = relationship(
        back_populates="department",
        cascade="all, delete-orphan",
    )


class Specialization(Base):
    __tablename__ = "specializations"
    __table_args__ = (
        UniqueConstraint("department_id", "slug", name="uq_specialization_dept_slug"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    department_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)

    department: Mapped[Department] = relationship(back_populates="specializations")
