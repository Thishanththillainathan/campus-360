from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.ecosystem import GlobalPathway
from app.schemas.ecosystem import GlobalPathwayResponse

router = APIRouter(prefix="/global-pathways", tags=["global-pathways"])


@router.get("", response_model=list[GlobalPathwayResponse])
def list_global_pathways(
    country_code: str | None = Query(default=None),
    career_slug: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[GlobalPathwayResponse]:
    stmt = select(GlobalPathway).order_by(GlobalPathway.country_name, GlobalPathway.pathway_title)
    if country_code:
        stmt = stmt.where(GlobalPathway.country_code == country_code.strip().upper())
    if career_slug:
        stmt = stmt.where(GlobalPathway.career_slug == career_slug.strip().lower())

    rows = db.scalars(stmt).all()
    q_lower = q.strip().lower() if q else None
    results: list[GlobalPathwayResponse] = []
    for r in rows:
        if q_lower and q_lower not in r.pathway_title.lower() and q_lower not in r.country_name.lower():
            continue
        results.append(
            GlobalPathwayResponse(
                slug=r.slug,
                country_code=r.country_code,
                country_name=r.country_name,
                career_slug=r.career_slug,
                pathway_title=r.pathway_title,
                qualification_summary=r.qualification_summary,
                licensing_body=r.licensing_body,
                language_requirements=r.language_requirements,
                further_education_options=r.further_education_options,
                document_checklist=r.document_checklist_json or [],
                is_official_rule=r.is_official_rule,
                disclaimer=r.disclaimer,
                source_title=r.source_title,
                source_url=r.source_url,
                source_type=r.source_type,
                jurisdiction=r.jurisdiction,
                verification_status=r.verification_status,
                last_reviewed_at=r.last_reviewed_at,
            )
        )
    return results
