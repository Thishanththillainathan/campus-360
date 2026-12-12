"""Pure deterministic competency evaluation engine (zero DB/network/LLM I/O).

Assumptions documented per specification:
- Skill levels use an integer 0..4 scale.
- Evidence confidence uses the highest applicable tier:
  * self-reported only: 0.3
  * completed learning task OR project URL without passed quiz: 0.6
  * quiz passed (>= 70%): 0.8
  * quiz passed (>= 70%) AND project URL attached: 1.0
- Quiz score brackets cap effective level:
  * < 50%  -> cap 1
  * 50-69% -> cap 2 (not passing)
  * 70-89% -> cap 3 (passing)
  * >= 90% -> cap 4 (passing)
- Effective level never exceeds claimed_level:
  * With quiz attempt: min(claimed_level, quiz_cap)
  * Without quiz, with task or project URL: min(claimed_level, 2)
  * Without any evidence: min(claimed_level, 1)
"""

from collections import defaultdict

from app.engine.graph import count_all_downstream_dependents, validate_acyclic_and_depths
from app.engine.types import (
    GapAnalysisResult,
    PrerequisiteEdge,
    SkillEvaluation,
    SkillRequirementInput,
)

QUIZ_PASS_THRESHOLD = 70.0


def compute_quiz_cap(best_quiz_score: float | None) -> int | None:
    """Return the maximum allowed effective level implied by the best quiz score."""
    if best_quiz_score is None:
        return None
    if best_quiz_score < 50.0:
        return 1
    if best_quiz_score < QUIZ_PASS_THRESHOLD:
        return 2
    if best_quiz_score < 90.0:
        return 3
    return 4


def compute_evidence_confidence(
    has_completed_task: bool,
    has_project_url: bool,
    best_quiz_score: float | None,
) -> tuple[float, str]:
    """Return (confidence_score, tier_label) from student evidence."""
    quiz_passed = best_quiz_score is not None and best_quiz_score >= QUIZ_PASS_THRESHOLD
    if quiz_passed and has_project_url:
        return 1.0, "quiz_passed_and_project"
    if quiz_passed:
        return 0.8, "quiz_passed"
    if has_completed_task or has_project_url:
        if has_completed_task and has_project_url:
            return 0.6, "task_and_project_no_quiz"
        return (0.6, "task_completed") if has_completed_task else (0.6, "project_url_only")
    return 0.3, "self_reported_only"


def compute_effective_level(
    claimed_level: int,
    has_completed_task: bool,
    has_project_url: bool,
    best_quiz_score: float | None,
) -> tuple[int, int | None]:
    """Compute effective skill level (0..4) bounded by claimed_level and evidence."""
    clamped_claimed = max(0, min(4, int(claimed_level)))
    quiz_cap = compute_quiz_cap(best_quiz_score)
    if quiz_cap is not None:
        return min(clamped_claimed, quiz_cap), quiz_cap
    if has_completed_task or has_project_url:
        return min(clamped_claimed, 2), None
    return min(clamped_claimed, 1), None


def evaluate_career_readiness(
    career_slug: str,
    inputs: list[SkillRequirementInput],
    edges: list[PrerequisiteEdge],
) -> GapAnalysisResult:
    """
    Deterministically evaluate claimed vs evidenced coverage, prerequisite locks,
    skill gaps, priority ranking, and human-readable explainability breakdowns.
    """
    if not inputs:
        return GapAnalysisResult(
            career_slug=career_slug,
            claimed_coverage=0.0,
            evidenced_coverage=0.0,
            coverage_gap=0.0,
            met_count=0,
            partial_count=0,
            missing_count=0,
            locked_count=0,
            skills=[],
            prioritized_gaps=[],
        )

    skill_slugs = {item.skill_slug for item in inputs}
    scoped_edges = [
        edge
        for edge in edges
        if edge.skill_slug in skill_slugs and edge.prerequisite_slug in skill_slugs
    ]

    validate_acyclic_and_depths(skill_slugs, scoped_edges)
    dependents_counts = count_all_downstream_dependents(skill_slugs, scoped_edges)

    # First pass: compute effective level and confidence per skill
    computed: dict[str, tuple[int, float, str, int | None]] = {}
    name_by_slug = {item.skill_slug: item.skill_name for item in inputs}

    for item in inputs:
        eff, quiz_cap = compute_effective_level(
            item.claimed_level,
            item.has_completed_task,
            item.has_project_url,
            item.best_quiz_score,
        )
        conf, tier = compute_evidence_confidence(
            item.has_completed_task,
            item.has_project_url,
            item.best_quiz_score,
        )
        computed[item.skill_slug] = (eff, conf, tier, quiz_cap)

    prereqs_by_skill: dict[str, list[PrerequisiteEdge]] = defaultdict(list)
    for edge in scoped_edges:
        prereqs_by_skill[edge.skill_slug].append(edge)

    total_weight = sum(item.importance_weight for item in inputs)
    claimed_weighted_sum = 0.0
    evidenced_weighted_sum = 0.0

    evaluations: list[SkillEvaluation] = []
    met_count = 0
    partial_count = 0
    missing_count = 0
    locked_count = 0

    for item in inputs:
        eff, conf, tier, quiz_cap = computed[item.skill_slug]
        req = max(1, min(4, item.required_level))
        weight = max(1, min(3, item.importance_weight))
        claimed = max(0, min(4, item.claimed_level))

        claimed_ratio = min(claimed / req, 1.0)
        evidenced_ratio = min(eff / req, 1.0) * conf
        claimed_weighted_sum += weight * claimed_ratio
        evidenced_weighted_sum += weight * evidenced_ratio

        gap = max(req - eff, 0)
        dep_count = dependents_counts.get(item.skill_slug, 0)
        priority_score = round(float(weight * gap * (1 + dep_count)), 4)

        if gap == 0:
            status = "met"
            met_count += 1
        elif eff > 0:
            status = "partial"
            partial_count += 1
        else:
            status = "missing"
            missing_count += 1

        unmet_prereq_labels: list[str] = []
        unmet_prereq_slugs: list[str] = []
        for edge in sorted(prereqs_by_skill[item.skill_slug], key=lambda e: e.prerequisite_slug):
            prereq_eff = computed[edge.prerequisite_slug][0]
            if prereq_eff < edge.min_level:
                unmet_prereq_slugs.append(edge.prerequisite_slug)
                unmet_prereq_labels.append(
                    f"{name_by_slug[edge.prerequisite_slug]} level {edge.min_level}"
                )

        is_locked = len(unmet_prereq_slugs) > 0
        if is_locked:
            locked_count += 1
        lock_reason = f"Needs {', '.join(unmet_prereq_labels)}" if is_locked else None

        reason_parts = [
            f"Claimed {claimed}/{req}",
            f"effective {eff}/{req}",
            f"confidence {conf:.2f} ({tier})",
        ]
        if quiz_cap is not None:
            reason_parts.append(f"quiz cap {quiz_cap} ({item.best_quiz_score:.0f}%)")
        if gap > 0:
            reason_parts.append(
                f"priority {priority_score:g} = w({weight}) * gap({gap}) * (1 + deps({dep_count}))"
            )
        if lock_reason:
            reason_parts.append(f"locked: {lock_reason}")

        evaluations.append(
            SkillEvaluation(
                skill_slug=item.skill_slug,
                skill_name=item.skill_name,
                category=item.category,
                required_level=req,
                importance_weight=weight,
                claimed_level=claimed,
                effective_level=eff,
                confidence=conf,
                confidence_tier=tier,
                quiz_cap=quiz_cap,
                best_quiz_score=item.best_quiz_score,
                has_completed_task=item.has_completed_task,
                has_project_url=item.has_project_url,
                gap=gap,
                dependents_count=dep_count,
                priority_score=priority_score,
                status=status,
                is_locked=is_locked,
                unmet_prerequisites=unmet_prereq_slugs,
                lock_reason=lock_reason,
                explanation="; ".join(reason_parts),
                estimated_effort_hours=item.estimated_effort_hours,
            )
        )

    claimed_pct = round((claimed_weighted_sum / total_weight) * 100.0, 2)
    evidenced_pct = round((evidenced_weighted_sum / total_weight) * 100.0, 2)

    sorted_evals = sorted(
        evaluations,
        key=lambda e: (-e.priority_score, e.estimated_effort_hours, e.skill_name),
    )
    prioritized_gaps = [e for e in sorted_evals if e.gap > 0]

    return GapAnalysisResult(
        career_slug=career_slug,
        claimed_coverage=claimed_pct,
        evidenced_coverage=evidenced_pct,
        coverage_gap=round(claimed_pct - evidenced_pct, 2),
        met_count=met_count,
        partial_count=partial_count,
        missing_count=missing_count,
        locked_count=locked_count,
        skills=sorted_evals,
        prioritized_gaps=prioritized_gaps,
    )
