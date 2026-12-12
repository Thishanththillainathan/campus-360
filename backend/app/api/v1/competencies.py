from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models.career import CareerRequirement, Skill
from app.schemas.career import UniversalCompetencyResponse

router = APIRouter(prefix="/competencies", tags=["competencies"])


@router.get("", response_model=list[UniversalCompetencyResponse])
def list_competencies(
    competency_family: str | None = Query(default=None),
    category: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[UniversalCompetencyResponse]:
    stmt = (
        select(Skill)
        .options(selectinload(Skill.career_requirements).selectinload(CareerRequirement.career))
        .order_by(Skill.name)
    )
    if competency_family:
        stmt = stmt.where(Skill.competency_family == competency_family)
    if category:
        stmt = stmt.where(Skill.category == category)
    if verification_status:
        stmt = stmt.where(Skill.verification_status == verification_status)

    skills = db.scalars(stmt).all()
    q_lower = q.strip().lower() if q else None
    results: list[UniversalCompetencyResponse] = []
    for s in skills:
        if q_lower and q_lower not in s.name.lower() and q_lower not in s.description.lower():
            continue
        results.append(
            UniversalCompetencyResponse(
                slug=s.slug,
                name=s.name,
                category=s.category,
                competency_family=s.competency_family,
                description=s.description,
                learning_outcomes=s.learning_outcomes_json or [],
                assessment_methods=s.assessment_methods_json or [],
                evidence_types=s.evidence_types_json or [],
                content_version=s.content_version,
                source_title=s.source_title,
                source_url=s.source_url,
                source_type=s.source_type,
                verification_status=s.verification_status,
                last_reviewed_at=s.last_reviewed_at,
                career_slugs=sorted({cr.career.slug for cr in s.career_requirements}),
            )
        )
    return results
