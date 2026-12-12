from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class QuizQuestionPublic(BaseModel):
    id: UUID
    order_index: int
    prompt: str
    options: list[str]


class QuizAttemptSummary(BaseModel):
    id: UUID
    score_percent: float
    correct_count: int
    total_questions: int
    passed: bool
    created_at: datetime


class SkillQuizResponse(BaseModel):
    skill_slug: str
    skill_name: str
    passing_threshold: float = 70.0
    questions: list[QuizQuestionPublic]
    recent_attempts: list[QuizAttemptSummary]


class QuizSubmitRequest(BaseModel):
    answers: list[int] = Field(..., min_length=1, max_length=20)


class QuizQuestionFeedback(BaseModel):
    order_index: int
    prompt: str
    selected_index: int
    correct_index: int
    is_correct: bool
    explanation: str


class RecalculationDiffResponse(BaseModel):
    claimed_before: float
    claimed_after: float
    evidenced_before: float
    evidenced_after: float
    evidenced_delta: float
    newly_unlocked_skills: list[str]
    reordered_top_priorities: list[str]
    summary: str


class QuizSubmitResponse(BaseModel):
    attempt: QuizAttemptSummary
    feedback: list[QuizQuestionFeedback]
    diff: RecalculationDiffResponse | None = None
