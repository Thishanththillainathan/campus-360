from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class SkillClaimItem(BaseModel):
    skill_slug: str = Field(..., min_length=1, max_length=100)
    claimed_level: int = Field(..., ge=0, le=4)


class SkillClaimsUpdateRequest(BaseModel):
    claims: list[SkillClaimItem] = Field(..., min_length=1, max_length=100)


class StudentSkillStateResponse(BaseModel):
    skill_slug: str
    skill_name: str
    category: str
    description: str
    required_level: int
    importance_weight: int
    claimed_level: int
    effective_level: int
    confidence: float
    confidence_tier: str
    best_quiz_score: float | None
    has_project_url: bool
    has_completed_task: bool
    is_locked: bool
    lock_reason: str | None


class EvidenceCreateRequest(BaseModel):
    skill_slug: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=2, max_length=200)
    url: HttpUrl
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Project title must be at least 2 characters")
        return cleaned


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    skill_slug: str
    skill_name: str
    evidence_type: str
    title: str | None
    url: str | None
    notes: str | None
    is_demo: bool
    created_at: datetime
