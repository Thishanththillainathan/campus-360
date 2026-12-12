from dataclasses import dataclass, field


@dataclass(frozen=True)
class SkillRequirementInput:
    skill_slug: str
    skill_name: str
    category: str
    required_level: int  # 1..4
    importance_weight: int  # 1..3
    claimed_level: int  # 0..4
    has_completed_task: bool = False
    has_project_url: bool = False
    best_quiz_score: float | None = None  # 0..100 or None if never attempted
    estimated_effort_hours: int = 4


@dataclass(frozen=True)
class PrerequisiteEdge:
    skill_slug: str
    prerequisite_slug: str
    min_level: int = 2


@dataclass(frozen=True)
class SkillEvaluation:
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
    status: str  # "met" | "partial" | "missing"
    is_locked: bool
    unmet_prerequisites: list[str]
    lock_reason: str | None
    explanation: str
    estimated_effort_hours: int


@dataclass(frozen=True)
class GapAnalysisResult:
    career_slug: str
    claimed_coverage: float  # 0..100
    evidenced_coverage: float  # 0..100
    coverage_gap: float  # claimed - evidenced
    met_count: int
    partial_count: int
    missing_count: int
    locked_count: int
    skills: list[SkillEvaluation]
    prioritized_gaps: list[SkillEvaluation]
    disclaimer: str = (
        "Evidence-based skill coverage reflects deterministic competency evidence, "
        "not an employment probability."
    )


@dataclass(frozen=True)
class RoadmapStagePlan:
    stage_number: int
    depth: int
    title: str
    skill_slugs: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RecalculationDiff:
    claimed_before: float
    claimed_after: float
    evidenced_before: float
    evidenced_after: float
    evidenced_delta: float
    newly_unlocked_skills: list[str]
    reordered_top_priorities: list[str]
    summary: str
