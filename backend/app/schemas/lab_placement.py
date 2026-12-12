from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl


class LabProjectResponse(BaseModel):
    id: UUID
    slug: str
    domain_slug: str | None = None
    domain_name: str | None = None
    discipline_name: str
    title: str
    project_type: str
    difficulty: str
    objectives: list[str]
    instructions: str
    deliverables: list[str]
    rubric: list[dict]
    required_skills: list[str]
    prerequisites: list[str]
    evidence_requirements: str
    estimated_hours: int


class ProjectSubmissionCreateRequest(BaseModel):
    project_id: UUID
    artifact_url: HttpUrl
    summary_text: str = Field(..., min_length=10, max_length=3000)


class ProjectSubmissionReviewRequest(BaseModel):
    score_percent: float = Field(..., ge=0.0, le=100.0)
    feedback: str = Field(..., min_length=2, max_length=2000)
    verified: bool = True


class ProjectSubmissionResponse(BaseModel):
    id: UUID
    project_id: UUID
    project_slug: str
    project_title: str
    project_type: str
    discipline_name: str
    artifact_url: str
    summary_text: str
    status: str
    review_feedback: str | None
    score_percent: float | None
    submitted_at: datetime
    reviewed_at: datetime | None


class ResumeProfileUpdateRequest(BaseModel):
    headline: str = Field(default="", max_length=200)
    summary: str = Field(default="", max_length=2000)
    education: list[dict] = Field(default_factory=list, max_length=10)
    experience: list[dict] = Field(default_factory=list, max_length=20)
    achievements: list[str] = Field(default_factory=list, max_length=20)


class ResumeProfileResponse(BaseModel):
    full_name: str
    email: str
    headline: str
    summary: str
    education: list[dict]
    experience: list[dict]
    achievements: list[str]
    verified_skills: list[dict]
    verified_projects: list[dict]
    updated_at: datetime


ApplicationStatus = Literal["saved", "applied", "interviewing", "offer", "closed"]


class JobApplicationCreateRequest(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=160)
    role_title: str = Field(..., min_length=2, max_length=160)
    career_slug: str | None = Field(default=None, max_length=80)
    source_url: HttpUrl | None = None
    status: ApplicationStatus = "saved"
    applied_date: date | None = None
    notes: str | None = Field(default=None, max_length=1000)


class JobApplicationUpdateRequest(BaseModel):
    status: ApplicationStatus | None = None
    notes: str | None = Field(default=None, max_length=1000)
    applied_date: date | None = None


class JobApplicationResponse(BaseModel):
    id: UUID
    company_name: str
    role_title: str
    career_slug: str | None
    source_url: str | None
    status: str
    applied_date: date | None
    notes: str | None
    created_at: datetime


class JdMatchRequest(BaseModel):
    job_description: str = Field(..., min_length=20, max_length=10000)


class JdMatchResponse(BaseModel):
    matched_skills: list[dict]
    missing_skills: list[dict]
    match_ratio_percent: float
    disclaimer: str = (
        "Deterministic keyword-to-competency match only. Does not predict hiring or guarantee placement."
    )


class InterviewPromptResponse(BaseModel):
    id: UUID
    domain_slug: str
    discipline_name: str
    prompt_type: str
    prompt: str
    guidance: str
    rubric_points: list[str]
