from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator

ProjectEvidenceType = Literal["repository", "screenshot", "document", "demo"]


class StudentProjectCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=10, max_length=4000)
    category: str = Field(..., min_length=2, max_length=60)
    technologies: list[str] = Field(default_factory=list, max_length=20)
    start_date: date | None = None
    completion_date: date | None = None
    github_url: HttpUrl | None = None
    demo_url: HttpUrl | None = None
    skill_slugs: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("title", "description", "category")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


class StudentProjectUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=4000)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    technologies: list[str] | None = Field(default=None, max_length=20)
    start_date: date | None = None
    completion_date: date | None = None
    github_url: HttpUrl | None = None
    demo_url: HttpUrl | None = None


class ProjectSkillsAssignRequest(BaseModel):
    skill_slugs: list[str] = Field(..., min_length=1, max_length=25)
    proficiency_note: str | None = Field(default=None, max_length=200)


class ProjectEvidenceCreateRequest(BaseModel):
    evidence_url: HttpUrl
    evidence_type: ProjectEvidenceType
    description: str | None = Field(default=None, max_length=1000)


class EvidenceReviewCreateRequest(BaseModel):
    status: Literal["approved", "rejected"]
    remarks: str = Field(..., min_length=2, max_length=2000)


class EvidenceReviewItem(BaseModel):
    id: UUID
    reviewer_id: UUID | None
    reviewer_name: str | None = None
    status: str
    remarks: str
    reviewed_at: datetime


class ProjectEvidenceResponse(BaseModel):
    id: UUID
    project_id: UUID
    evidence_url: str
    evidence_type: str
    description: str | None
    status: str
    reviews: list[EvidenceReviewItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ProjectSkillItem(BaseModel):
    skill_id: UUID
    skill_slug: str
    skill_name: str
    category: str
    proficiency_note: str | None
    verification_state: str  # "self_declared_pending" | "approved_project_evidence"


class StudentProjectResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str
    category: str
    technologies: list[str]
    start_date: date | None
    completion_date: date | None
    github_url: str | None
    demo_url: str | None
    skills: list[ProjectSkillItem]
    evidence: list[ProjectEvidenceResponse]
    created_at: datetime
    updated_at: datetime
