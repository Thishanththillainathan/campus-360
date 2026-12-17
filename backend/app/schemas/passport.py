import re
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator

PassportVisibility = Literal["public", "private"]
SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{2,80}$")


class PassportUpdateRequest(BaseModel):
    slug: str | None = Field(default=None, min_length=3, max_length=80)
    visibility: PassportVisibility | None = None
    headline: str | None = Field(default=None, max_length=200)
    summary: str | None = Field(default=None, max_length=2000)
    avatar_url: HttpUrl | None = None
    university: str | None = Field(default=None, max_length=200)
    department: str | None = Field(default=None, max_length=120)
    academic_year: int | None = Field(default=None, ge=1, le=6)
    career_interests: str | None = Field(default=None, max_length=1000)
    technical_interests: str | None = Field(default=None, max_length=1000)

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().lower()
        if not SLUG_PATTERN.match(cleaned):
            raise ValueError(
                "Slug must be 3-81 characters using lowercase letters, digits, and hyphens."
            )
        return cleaned


class PassportSkillItem(BaseModel):
    skill_id: UUID
    skill_slug: str
    skill_name: str
    category: str
    competency_level: int
    source: str
    confidence: float = 0.3
    is_verified: bool = False
    updated_at: datetime


class CertificateCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    issuer: str = Field(..., min_length=2, max_length=180)
    issue_date: date | None = None
    credential_id: str | None = Field(default=None, max_length=120)
    file_url: HttpUrl | None = None

    @field_validator("title", "issuer")
    @classmethod
    def clean_required(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must be at least 2 characters")
        return cleaned


class CertificateResponse(BaseModel):
    id: UUID
    title: str
    issuer: str
    issue_date: date | None
    credential_id: str | None
    file_url: str | None
    verification_status: str
    created_at: datetime


class PassportEvidenceAttachRequest(BaseModel):
    evidence_id: UUID


class PassportEvidenceItem(BaseModel):
    id: UUID
    evidence_id: UUID
    skill_slug: str
    skill_name: str
    evidence_type: str
    title: str | None
    url: str | None
    created_at: datetime


class PassportProjectSummary(BaseModel):
    id: UUID
    title: str
    category: str
    github_url: str | None
    demo_url: str | None
    skills: list[str]
    approved_evidence_count: int
    pending_evidence_count: int


class PassportAchievementSummary(BaseModel):
    slug: str
    name: str
    description: str
    category: str
    points: int
    earned_at: datetime


class PassportAnalytics(BaseModel):
    total_skills_assessed: int
    verified_skills_count: int
    competency_distribution: dict[str, int]
    projects_completed: int
    certificates_earned: int
    achievements_earned: int
    total_points: int
    current_streak: int


class PassportResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    email: str | None = None
    slug: str
    visibility: PassportVisibility
    headline: str
    summary: str
    avatar_url: str | None
    university: str | None
    department: str | None
    academic_year: int | None
    career_interests: str | None
    technical_interests: str | None
    skills: list[PassportSkillItem]
    certificates: list[CertificateResponse]
    evidence: list[PassportEvidenceItem]
    projects: list[PassportProjectSummary]
    achievements: list[PassportAchievementSummary]
    analytics: PassportAnalytics
    updated_at: datetime


class PublicPassportResponse(BaseModel):
    full_name: str
    slug: str
    visibility: PassportVisibility
    headline: str
    summary: str
    avatar_url: str | None
    university: str | None
    department: str | None
    academic_year: int | None
    career_interests: str | None
    technical_interests: str | None
    skills: list[PassportSkillItem]
    certificates: list[CertificateResponse]
    evidence: list[PassportEvidenceItem]
    projects: list[PassportProjectSummary]
    achievements: list[PassportAchievementSummary]
    analytics: PassportAnalytics
    updated_at: datetime


class PassportSkillsDetailResponse(BaseModel):
    skills: list[PassportSkillItem]
    improvement_history: list[dict]
    available_evidence: list[dict]
