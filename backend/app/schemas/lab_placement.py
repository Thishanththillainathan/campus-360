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


# --- Module 05: Placement Preparation Center Extensions ---

class PlacementQuestionPublic(BaseModel):
    id: UUID
    order_index: int
    topic: str
    question: str
    options: list[str]


class PlacementQuestionSetSummary(BaseModel):
    id: UUID
    slug: str
    title: str
    category: str
    difficulty: str
    time_limit_minutes: int
    question_count: int


class PlacementQuestionSetDetail(PlacementQuestionSetSummary):
    questions: list[PlacementQuestionPublic]


class PlacementAttemptStartRequest(BaseModel):
    set_id: UUID


class PlacementAttemptAnswerItem(BaseModel):
    question_id: UUID
    answer: int = Field(..., ge=0, le=3)


class PlacementAttemptSubmitRequest(BaseModel):
    answers: list[PlacementAttemptAnswerItem] = Field(..., min_length=1, max_length=100)


class PlacementQuestionFeedback(BaseModel):
    question_id: UUID
    order_index: int
    topic: str
    question: str
    selected_answer: int
    correct_answer: int
    is_correct: bool
    explanation: str


class PlacementAttemptResponse(BaseModel):
    id: UUID
    set_id: UUID
    set_title: str
    category: str
    difficulty: str
    score: float | None
    correct_count: int | None
    total_questions: int
    started_at: datetime
    completed_at: datetime | None
    feedback: list[PlacementQuestionFeedback] = Field(default_factory=list)


class InterviewRecordCreateRequest(BaseModel):
    company: str = Field(..., min_length=2, max_length=160)
    role: str = Field(..., min_length=2, max_length=160)
    interview_type: Literal["technical", "hr", "mock"] = "technical"
    interview_date: date | None = None
    outcome: str = Field(default="scheduled", max_length=32)
    notes: str | None = Field(default=None, max_length=2000)
    feedback: str | None = Field(default=None, max_length=2000)


class InterviewRecordUpdateRequest(BaseModel):
    outcome: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=2000)
    feedback: str | None = Field(default=None, max_length=2000)
    interview_date: date | None = None


class InterviewRecordResponse(BaseModel):
    id: UUID
    company: str
    role: str
    interview_type: str
    interview_date: date | None
    outcome: str
    notes: str | None
    feedback: str | None
    created_at: datetime
    updated_at: datetime


class CodingPracticeCreateRequest(BaseModel):
    platform: str = Field(..., min_length=2, max_length=60)
    profile_url: HttpUrl | None = None
    topic: str = Field(..., min_length=2, max_length=100)
    problem_title: str = Field(..., min_length=2, max_length=200)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    status: Literal["solved", "attempted", "revisit"] = "solved"
    notes: str | None = Field(default=None, max_length=1000)


class CodingPracticeResponse(BaseModel):
    id: UUID
    platform: str
    profile_url: str | None
    topic: str
    problem_title: str
    difficulty: str
    status: str
    notes: str | None
    solved_at: datetime


class CompanyProfileResponse(BaseModel):
    id: UUID
    slug: str
    name: str
    industry: str
    eligibility_criteria: str
    selection_process: list[str]
    prep_checklist: list[str]
    target_roles: list[str]


class PreparationTaskCreateRequest(BaseModel):
    company_id: UUID | None = None
    title: str = Field(..., min_length=2, max_length=200)
    category: str = Field(default="general", max_length=48)
    due_date: date | None = None


class PreparationTaskUpdateRequest(BaseModel):
    status: Literal["pending", "in_progress", "completed"] | None = None
    due_date: date | None = None


class PreparationTaskResponse(BaseModel):
    id: UUID
    company_id: UUID | None
    title: str
    category: str
    status: str
    due_date: date | None
    created_at: datetime
    updated_at: datetime


class PlacementAnalyticsResponse(BaseModel):
    total_tests_completed: int
    average_score: float
    best_score: float
    category_performance: list[dict]
    topic_accuracy: list[dict]
    coding_problems_solved: int
    interviews_logged: int
    prep_tasks_completed: int
    prep_tasks_total: int
