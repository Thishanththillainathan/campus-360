from pydantic import BaseModel


class SkillEvaluationResponse(BaseModel):
    skill_slug: str
    skill_name: str
    category: str
    required_level: int
    importance_weight: int
    claimed_level: int
    effective_level: int
    confidence: float
    confidence_tier: str
    quiz_cap: int | None
    best_quiz_score: float | None
    has_completed_task: bool
    has_project_url: bool
    gap: int
    dependents_count: int
    priority_score: float
    status: str
    is_locked: bool
    unmet_prerequisites: list[str]
    lock_reason: str | None
    explanation: str
    estimated_effort_hours: int


class GapAnalysisResponse(BaseModel):
    career_slug: str
    career_title: str
    claimed_coverage: float
    evidenced_coverage: float
    coverage_gap: float
    met_count: int
    partial_count: int
    missing_count: int
    locked_count: int
    skills: list[SkillEvaluationResponse]
    prioritized_gaps: list[SkillEvaluationResponse]
    disclaimer: str
