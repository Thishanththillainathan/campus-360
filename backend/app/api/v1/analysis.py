from collections import defaultdict
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.advanced_learning import StudentCareerGoal
from app.models.career import CareerPath, Skill
from app.models.user import User
from app.schemas.advanced_learning import (
    CareerGoalItem,
    MultiCareerAnalysisResponse,
    SharedCompetencySummary,
)
from app.schemas.analysis import GapAnalysisResponse, SkillEvaluationResponse
from app.services.analysis_service import run_gap_analysis_for_user

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("", response_model=GapAnalysisResponse)
def get_gap_analysis(
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GapAnalysisResponse:
    career, result, _ = run_gap_analysis_for_user(db, current_user, career_slug)

    return GapAnalysisResponse(
        career_slug=career.slug,
        career_title=career.title,
        claimed_coverage=result.claimed_coverage,
        evidenced_coverage=result.evidenced_coverage,
        coverage_gap=result.coverage_gap,
        met_count=result.met_count,
        partial_count=result.partial_count,
        missing_count=result.missing_count,
        locked_count=result.locked_count,
        skills=[SkillEvaluationResponse(**asdict(s)) for s in result.skills],
        prioritized_gaps=[
            SkillEvaluationResponse(**asdict(s)) for s in result.prioritized_gaps
        ],
        disclaimer=result.disclaimer,
    )


@router.get("/multi-career", response_model=MultiCareerAnalysisResponse)
def get_multi_career_gap_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiCareerAnalysisResponse:
    goal_rows = db.execute(
        select(StudentCareerGoal, CareerPath)
        .join(CareerPath, CareerPath.id == StudentCareerGoal.career_id)
        .where(StudentCareerGoal.user_id == current_user.id)
        .order_by(StudentCareerGoal.priority_rank.asc())
    ).all()

    goals: list[CareerGoalItem] = []
    if goal_rows:
        goals = [
            CareerGoalItem(
                career_slug=c.slug,
                career_title=c.title,
                priority_rank=g.priority_rank,
                is_primary=g.is_primary,
            )
            for g, c in goal_rows
        ]
    elif current_user.profile and current_user.profile.target_career_slug:
        c = db.scalar(
            select(CareerPath).where(CareerPath.slug == current_user.profile.target_career_slug)
        )
        if c:
            goals = [
                CareerGoalItem(
                    career_slug=c.slug,
                    career_title=c.title,
                    priority_rank=1,
                    is_primary=True,
                )
            ]

    if not goals:
        raise HTTPException(
            status_code=400,
            detail="No target career goals selected yet.",
        )

    analyses: list[GapAnalysisResponse] = []
    skill_occurrences: dict[str, list[tuple[str, float, int, int]]] = defaultdict(list)
    skill_names: dict[str, str] = {}

    for goal in goals:
        career, res, _ = run_gap_analysis_for_user(db, current_user, goal.career_slug)
        analyses.append(
            GapAnalysisResponse(
                career_slug=career.slug,
                career_title=career.title,
                claimed_coverage=res.claimed_coverage,
                evidenced_coverage=res.evidenced_coverage,
                coverage_gap=res.coverage_gap,
                met_count=res.met_count,
                partial_count=res.partial_count,
                missing_count=res.missing_count,
                locked_count=res.locked_count,
                skills=[SkillEvaluationResponse(**asdict(s)) for s in res.skills],
                prioritized_gaps=[
                    SkillEvaluationResponse(**asdict(s)) for s in res.prioritized_gaps
                ],
                disclaimer=res.disclaimer,
            )
        )
        for s in res.skills:
            skill_names[s.skill_slug] = s.skill_name
            skill_occurrences[s.skill_slug].append(
                (career.slug, s.priority_score, s.effective_level, s.required_level)
            )

    family_map = {
        s.slug: s.competency_family
        for s in db.scalars(
            select(Skill).where(Skill.slug.in_(list(skill_occurrences.keys())))
        ).all()
    }

    shared: list[SharedCompetencySummary] = []
    for slug, occs in skill_occurrences.items():
        if len(occs) >= 2 or len(goals) == 1:
            shared.append(
                SharedCompetencySummary(
                    skill_slug=slug,
                    skill_name=skill_names[slug],
                    competency_family=family_map.get(slug, "technical"),
                    career_slugs=[o[0] for o in occs],
                    combined_priority_score=round(sum(o[1] for o in occs), 2),
                    effective_level=occs[0][2],
                    max_required_level=max(o[3] for o in occs),
                )
            )

    shared.sort(key=lambda item: (-len(item.career_slugs), -item.combined_priority_score, item.skill_name))
    recommended_sequence = [
        item.skill_name for item in shared if item.combined_priority_score > 0
    ][:6]

    return MultiCareerAnalysisResponse(
        goals=goals,
        analyses=analyses,
        shared_competencies=shared,
        recommended_sequence=recommended_sequence,
    )
