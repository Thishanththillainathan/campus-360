"""Service layer loading student state from PostgreSQL and calling pure engine logic."""

from collections import defaultdict
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.engine.competency import evaluate_career_readiness
from app.engine.roadmap import compute_recalculation_diff
from app.engine.types import (
    GapAnalysisResult,
    PrerequisiteEdge,
    RecalculationDiff,
    SkillRequirementInput,
)
from app.models.assessment import QuizAttempt, SkillEvidence, StudentSkill
from app.models.career import CareerPath, CareerRequirement, SkillPrerequisite
from app.models.roadmap import LearningTask, ProgressHistory, RoadmapTask
from app.models.user import User


def resolve_user_career(
    db: Session,
    user: User,
    career_slug: str | None = None,
) -> CareerPath:
    """Resolve the target CareerPath from explicit slug or the student's profile."""
    slug = career_slug or (user.profile.target_career_slug if user.profile else None)
    if not slug:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No target career selected. Complete onboarding or pick a career in Profile.",
        )

    career = db.scalar(
        select(CareerPath)
        .where(CareerPath.slug == slug, CareerPath.is_active.is_(True))
        .options(
            selectinload(CareerPath.requirements).selectinload(CareerRequirement.skill)
        )
    )
    if career is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected career path was not found.",
        )
    return career


def load_career_edges(db: Session, skill_ids: set[UUID]) -> list[PrerequisiteEdge]:
    """Load prerequisite edges among the given skill IDs as pure engine PrerequisiteEdge tuples."""
    if not skill_ids:
        return []

    rows = db.execute(
        select(SkillPrerequisite)
        .where(
            SkillPrerequisite.skill_id.in_(skill_ids),
            SkillPrerequisite.prerequisite_skill_id.in_(skill_ids),
        )
    ).scalars().all()

    from app.models.career import Skill

    skills = {
        s.id: s.slug for s in db.scalars(select(Skill).where(Skill.id.in_(skill_ids))).all()
    }
    edges: list[PrerequisiteEdge] = []
    for row in rows:
        if row.skill_id in skills and row.prerequisite_skill_id in skills:
            edges.append(
                PrerequisiteEdge(
                    skill_slug=skills[row.skill_id],
                    prerequisite_slug=skills[row.prerequisite_skill_id],
                    min_level=row.min_level,
                )
            )
    return edges


def run_gap_analysis_for_user(
    db: Session,
    user: User,
    career_slug: str | None = None,
) -> tuple[CareerPath, GapAnalysisResult, list[PrerequisiteEdge]]:
    """Compute live deterministic gap analysis for `user` and return (career, result, edges)."""
    career = resolve_user_career(db, user, career_slug)
    skill_ids = {req.skill_id for req in career.requirements}

    claimed_rows = db.scalars(
        select(StudentSkill).where(
            StudentSkill.user_id == user.id,
            StudentSkill.skill_id.in_(skill_ids),
        )
    ).all()
    claimed_map = {row.skill_id: row.claimed_level for row in claimed_rows}

    evidence_rows = db.scalars(
        select(SkillEvidence).where(
            SkillEvidence.user_id == user.id,
            SkillEvidence.skill_id.in_(skill_ids),
        )
    ).all()
    evidence_types_by_skill: dict[UUID, set[str]] = defaultdict(set)
    for ev in evidence_rows:
        evidence_types_by_skill[ev.skill_id].add(ev.evidence_type)

    completed_roadmap_skills = set(
        db.scalars(
            select(RoadmapTask.skill_id).where(
                RoadmapTask.user_id == user.id,
                RoadmapTask.skill_id.in_(skill_ids),
                RoadmapTask.is_completed.is_(True),
            )
        ).all()
    )

    quiz_rows = db.execute(
        select(QuizAttempt.skill_id, func.max(QuizAttempt.score_percent))
        .where(
            QuizAttempt.user_id == user.id,
            QuizAttempt.skill_id.in_(skill_ids),
        )
        .group_by(QuizAttempt.skill_id)
    ).all()
    best_quiz_by_skill = {skill_id: float(score) for skill_id, score in quiz_rows}

    effort_rows = db.execute(
        select(LearningTask.skill_id, func.sum(LearningTask.estimated_hours))
        .where(LearningTask.skill_id.in_(skill_ids))
        .group_by(LearningTask.skill_id)
    ).all()
    effort_by_skill = {skill_id: int(hours or 4) for skill_id, hours in effort_rows}

    inputs: list[SkillRequirementInput] = []
    for req in career.requirements:
        ev_types = evidence_types_by_skill[req.skill_id]
        has_task = ("task_completed" in ev_types) or (req.skill_id in completed_roadmap_skills)
        has_project = "project_url" in ev_types
        inputs.append(
            SkillRequirementInput(
                skill_slug=req.skill.slug,
                skill_name=req.skill.name,
                category=req.skill.category,
                required_level=req.required_level,
                importance_weight=req.importance_weight,
                claimed_level=claimed_map.get(req.skill_id, 0),
                has_completed_task=has_task,
                has_project_url=has_project,
                best_quiz_score=best_quiz_by_skill.get(req.skill_id),
                estimated_effort_hours=effort_by_skill.get(req.skill_id, 4),
            )
        )

    edges = load_career_edges(db, skill_ids)
    result = evaluate_career_readiness(career.slug, inputs, edges)
    return career, result, edges


def record_recalculation_snapshot(
    db: Session,
    user: User,
    before: GapAnalysisResult | None,
    event_type: str,
    event_summary: str,
    career_slug: str | None = None,
) -> tuple[GapAnalysisResult, RecalculationDiff | None]:
    """Recompute readiness, compute diff against `before`, and persist a ProgressHistory row."""
    career, after, _ = run_gap_analysis_for_user(db, user, career_slug)
    diff: RecalculationDiff | None = None
    diff_payload: dict | None = None
    if before is not None:
        diff = compute_recalculation_diff(before, after)
        diff_payload = {
            "claimed_before": diff.claimed_before,
            "claimed_after": diff.claimed_after,
            "evidenced_before": diff.evidenced_before,
            "evidenced_after": diff.evidenced_after,
            "evidenced_delta": diff.evidenced_delta,
            "newly_unlocked_skills": diff.newly_unlocked_skills,
            "reordered_top_priorities": diff.reordered_top_priorities,
            "summary": diff.summary,
        }

    db.add(
        ProgressHistory(
            user_id=user.id,
            career_id=career.id,
            claimed_coverage=after.claimed_coverage,
            evidenced_coverage=after.evidenced_coverage,
            event_type=event_type,
            event_summary=event_summary[:300],
            diff_json=diff_payload,
        )
    )
    db.commit()
    return after, diff
