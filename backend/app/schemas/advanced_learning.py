from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl

from app.schemas.analysis import GapAnalysisResponse
from app.schemas.quiz import RecalculationDiffResponse


class AssessmentTemplateResponse(BaseModel):
    id: UUID
    skill_slug: str
    skill_name: str
    assessment_type: str
    title: str
    instructions: str
    rubric: list[dict]
    max_score: int
    passing_score: float
    version: str
    accommodations: dict


class AssessmentSubmitRequest(BaseModel):
    template_id: UUID
    response_text: str | None = Field(default=None, max_length=5000)
    attachment_url: HttpUrl | None = None
    self_check_scores: dict[str, int] = Field(default_factory=dict)
    accommodations_applied: list[str] = Field(default_factory=list, max_length=10)


class AssessmentVerifyRequest(BaseModel):
    score_percent: float = Field(..., ge=0.0, le=100.0)
    feedback: str = Field(..., min_length=2, max_length=2000)


class AssessmentSubmissionResponse(BaseModel):
    id: UUID
    template_id: UUID
    template_title: str
    assessment_type: str
    skill_slug: str
    skill_name: str
    response_text: str | None
    attachment_url: str | None
    score_percent: float
    passed: bool
    assessment_source: str
    status: str
    reviewer_feedback: str | None
    accommodations_applied: list[str]
    created_at: datetime
    reviewed_at: datetime | None
    diff: RecalculationDiffResponse | None = None


class CareerGoalItem(BaseModel):
    career_slug: str
    career_title: str
    priority_rank: int
    is_primary: bool


class CareerGoalsUpdateRequest(BaseModel):
    career_slugs: list[str] = Field(..., min_length=1, max_length=3)


class SharedCompetencySummary(BaseModel):
    skill_slug: str
    skill_name: str
    competency_family: str
    career_slugs: list[str]
    combined_priority_score: float
    effective_level: int
    max_required_level: int


class MultiCareerAnalysisResponse(BaseModel):
    goals: list[CareerGoalItem]
    analyses: list[GapAnalysisResponse]
    shared_competencies: list[SharedCompetencySummary]
    recommended_sequence: list[str]


Modality = Literal["balanced", "reading", "hands_on", "project_first"]


class LearningPreferenceResponse(BaseModel):
    preferred_modality: Modality
    session_length_minutes: int
    study_days: list[str]
    revision_interval_days: int
    weekly_hours: int


class LearningPreferenceUpdateRequest(BaseModel):
    preferred_modality: Modality = "balanced"
    session_length_minutes: int = Field(default=60, ge=20, le=180)
    study_days: list[str] = Field(..., min_length=1, max_length=7)
    revision_interval_days: int = Field(default=7, ge=3, le=30)


class ScheduleSessionItem(BaseModel):
    day: str
    focus_type: Literal["roadmap_task", "revision_review"]
    skill_slug: str
    skill_name: str
    title: str
    allocated_minutes: int
    reason: str


class PersonalizedScheduleResponse(BaseModel):
    weekly_hours: int
    session_length_minutes: int
    preferred_modality: str
    sessions: list[ScheduleSessionItem]
    due_revisions_count: int
