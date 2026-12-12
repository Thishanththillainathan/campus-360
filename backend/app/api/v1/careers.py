from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models.career import (
    CareerPath,
    CareerRequirement,
    CareerRole,
    CertificationRecord,
    Skill,
    SkillPrerequisite,
)
from app.models.lab_and_placement import LabProject
from app.models.taxonomy import EducationDomain
from app.schemas.career import (
    CareerComparisonResponse,
    CareerDetailResponse,
    CareerRecommendationsResponse,
    CareerRoleItem,
    CareerSkillRequirementResponse,
    CareerSummaryResponse,
    CertificationItem,
)

router = APIRouter(prefix="/careers", tags=["careers"])


def _domain_lookup(db: Session) -> dict:
    return {d.id: d for d in db.scalars(select(EducationDomain)).all()}


def _to_summary(c: CareerPath, domains_by_id: dict) -> CareerSummaryResponse:
    dom = domains_by_id.get(c.domain_id) if c.domain_id else None
    return CareerSummaryResponse(
        slug=c.slug,
        title=c.title,
        description=c.description,
        target_role_summary=c.target_role_summary,
        framework_version=c.framework_version,
        skill_count=len(c.requirements),
        domain_slug=dom.slug if dom else None,
        domain_name=dom.name if dom else None,
        discipline_slug=c.discipline_slug,
        related_disciplines=c.related_disciplines_json or [],
        relevant_qualifications=c.relevant_qualifications_json or [],
        verification_status=c.verification_status,
        jurisdiction=c.jurisdiction,
        regulated_disclaimer=c.regulated_disclaimer,
    )


@router.get("", response_model=list[CareerSummaryResponse])
def list_careers(
    domain_slug: str | None = Query(default=None),
    discipline: str | None = Query(default=None),
    q: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[CareerSummaryResponse]:
    domains_by_id = _domain_lookup(db)
    stmt = (
        select(CareerPath)
        .where(CareerPath.is_active.is_(True))
        .options(selectinload(CareerPath.requirements))
        .order_by(CareerPath.title)
    )
    if verification_status:
        stmt = stmt.where(CareerPath.verification_status == verification_status)

    careers = db.scalars(stmt).all()
    q_lower = q.strip().lower() if q else None
    disc_lower = discipline.strip().lower() if discipline else None

    results: list[CareerSummaryResponse] = []
    for c in careers:
        dom = domains_by_id.get(c.domain_id) if c.domain_id else None
        if domain_slug and (dom is None or dom.slug != domain_slug):
            continue
        if disc_lower and not any(
            disc_lower in d.lower() for d in (c.related_disciplines_json or [])
        ):
            continue
        if q_lower and (
            q_lower not in c.title.lower()
            and q_lower not in c.description.lower()
            and not any(q_lower in d.lower() for d in (c.related_disciplines_json or []))
        ):
            continue
        results.append(_to_summary(c, domains_by_id))
    return results


@router.get("/compare", response_model=CareerComparisonResponse)
def compare_careers(
    slugs: str = Query(..., description="Comma-separated list of 2 or 3 career slugs"),
    db: Session = Depends(get_db),
) -> CareerComparisonResponse:
    slug_list = [s.strip().lower() for s in slugs.split(",") if s.strip()]
    unique_slugs = list(dict.fromkeys(slug_list))
    if len(unique_slugs) < 2 or len(unique_slugs) > 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide between 2 and 3 distinct career slugs to compare.",
        )

    careers = db.scalars(
        select(CareerPath)
        .where(CareerPath.slug.in_(unique_slugs), CareerPath.is_active.is_(True))
        .options(
            selectinload(CareerPath.requirements).selectinload(CareerRequirement.skill)
        )
    ).all()
    by_slug = {c.slug: c for c in careers}
    missing = [s for s in unique_slugs if s not in by_slug]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career(s) not found: {', '.join(missing)}",
        )

    ordered = [by_slug[s] for s in unique_slugs]
    domains_by_id = _domain_lookup(db)

    skill_career_map: dict[str, list[dict]] = defaultdict(list)
    skill_meta: dict[str, dict] = {}
    for c in ordered:
        for req in c.requirements:
            skill_meta[req.skill.slug] = {
                "skill_slug": req.skill.slug,
                "skill_name": req.skill.name,
                "competency_family": req.skill.competency_family,
            }
            skill_career_map[req.skill.slug].append(
                {
                    "career_slug": c.slug,
                    "required_level": req.required_level,
                    "importance_weight": req.importance_weight,
                    "is_optional": req.is_optional,
                }
            )

    common_skills: list[dict] = []
    career_specific: dict[str, list[dict]] = {c.slug: [] for c in ordered}
    for s_slug, entries in sorted(skill_career_map.items()):
        if len(entries) >= 2:
            common_skills.append({**skill_meta[s_slug], "careers": entries})
        else:
            only = entries[0]
            career_specific[only["career_slug"]].append(
                {
                    **skill_meta[s_slug],
                    "required_level": only["required_level"],
                    "importance_weight": only["importance_weight"],
                    "is_optional": only["is_optional"],
                }
            )

    return CareerComparisonResponse(
        careers=[_to_summary(c, domains_by_id) for c in ordered],
        common_skills=common_skills,
        career_specific_skills=career_specific,
        qualification_differences={
            c.slug: c.relevant_qualifications_json or [] for c in ordered
        },
        practical_differences={c.slug: c.practical_expectations for c in ordered},
    )


@router.get("/{slug}", response_model=CareerDetailResponse)
def get_career_detail(slug: str, db: Session = Depends(get_db)) -> CareerDetailResponse:
    career = db.scalar(
        select(CareerPath)
        .where(CareerPath.slug == slug, CareerPath.is_active.is_(True))
        .options(
            selectinload(CareerPath.requirements).selectinload(CareerRequirement.skill),
            selectinload(CareerPath.roles),
        )
    )
    if career is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Career path not found.",
        )

    domains_by_id = _domain_lookup(db)
    dom = domains_by_id.get(career.domain_id) if career.domain_id else None

    skill_ids = {req.skill_id for req in career.requirements}
    all_skills = {
        s.id: s for s in db.scalars(select(Skill).where(Skill.id.in_(skill_ids))).all()
    }
    prereq_rows = db.scalars(
        select(SkillPrerequisite).where(
            SkillPrerequisite.skill_id.in_(skill_ids),
            SkillPrerequisite.prerequisite_skill_id.in_(skill_ids),
        )
    ).all()

    prereqs_by_skill: dict = defaultdict(list)
    for row in prereq_rows:
        prereq_skill = all_skills.get(row.prerequisite_skill_id)
        if prereq_skill:
            prereqs_by_skill[row.skill_id].append(
                {
                    "skill_slug": prereq_skill.slug,
                    "skill_name": prereq_skill.name,
                    "min_level": row.min_level,
                }
            )

    requirements = [
        CareerSkillRequirementResponse(
            skill_slug=req.skill.slug,
            skill_name=req.skill.name,
            category=req.skill.category,
            competency_family=req.skill.competency_family,
            description=req.skill.description,
            required_level=req.required_level,
            importance_weight=req.importance_weight,
            is_optional=req.is_optional,
            prerequisites=prereqs_by_skill[req.skill_id],
        )
        for req in sorted(
            career.requirements,
            key=lambda r: (r.is_optional, -r.importance_weight, r.skill.name),
        )
    ]

    cert_rows = db.scalars(
        select(CertificationRecord)
        .where(CertificationRecord.career_slug == career.slug)
        .order_by(CertificationRecord.name)
    ).all()

    return CareerDetailResponse(
        slug=career.slug,
        title=career.title,
        description=career.description,
        target_role_summary=career.target_role_summary,
        framework_version=career.framework_version,
        skill_count=len(requirements),
        domain_slug=dom.slug if dom else None,
        domain_name=dom.name if dom else None,
        discipline_slug=career.discipline_slug,
        related_disciplines=career.related_disciplines_json or [],
        relevant_qualifications=career.relevant_qualifications_json or [],
        verification_status=career.verification_status,
        jurisdiction=career.jurisdiction,
        regulated_disclaimer=career.regulated_disclaimer,
        entry_requirements=career.entry_requirements,
        tools_technologies=career.tools_technologies_json or [],
        practical_expectations=career.practical_expectations,
        internship_expectations=career.internship_expectations,
        typical_responsibilities=career.typical_responsibilities_json or [],
        industry_sectors=career.industry_sectors_json or [],
        further_education=career.further_education_json or [],
        alternative_careers=career.alternative_careers_json or [],
        progression_pathways=career.progression_pathways_json or [],
        roles=[
            CareerRoleItem(
                slug=r.slug,
                title=r.title,
                seniority_tier=r.seniority_tier,
                summary=r.summary,
                typical_skills=r.typical_skills_json or [],
                career_progression_note=r.career_progression_note,
                industry_sectors=r.industry_sectors_json or [],
            )
            for r in sorted(career.roles, key=lambda x: (x.seniority_tier, x.title))
        ],
        certifications=[CertificationItem.model_validate(c) for c in cert_rows],
        official_references=career.official_references_json or [],
        source_title=career.source_title,
        source_url=career.source_url,
        source_type=career.source_type,
        reviewer=career.reviewer,
        last_reviewed_at=career.last_reviewed_at,
        next_review_at=career.next_review_at,
        requirements=requirements,
    )


@router.get("/{slug}/recommendations", response_model=CareerRecommendationsResponse)
def get_career_recommendations(
    slug: str,
    db: Session = Depends(get_db),
) -> CareerRecommendationsResponse:
    career = db.scalar(
        select(CareerPath)
        .where(CareerPath.slug == slug, CareerPath.is_active.is_(True))
        .options(selectinload(CareerPath.requirements).selectinload(CareerRequirement.skill))
    )
    if career is None:
        raise HTTPException(status_code=404, detail="Career path not found.")

    certs = db.scalars(
        select(CertificationRecord).where(
            (CertificationRecord.career_slug == career.slug)
            | (CertificationRecord.domain_id == career.domain_id)
        )
    ).all()

    career_skill_slugs = {r.skill.slug for r in career.requirements}
    labs = db.scalars(select(LabProject).where(LabProject.is_active.is_(True))).all()
    matched_labs = []
    for lab in labs:
        overlap = len(career_skill_slugs & set(lab.required_skills_json or []))
        if overlap > 0 or lab.domain_id == career.domain_id:
            matched_labs.append(
                {
                    "slug": lab.slug,
                    "title": lab.title,
                    "project_type": lab.project_type,
                    "difficulty": lab.difficulty,
                    "estimated_hours": lab.estimated_hours,
                    "overlap_skills_count": overlap,
                }
            )
    matched_labs.sort(key=lambda x: (-x["overlap_skills_count"], x["title"]))

    return CareerRecommendationsResponse(
        career_slug=career.slug,
        career_title=career.title,
        certifications=[CertificationItem.model_validate(c) for c in certs[:6]],
        recommended_projects=matched_labs[:6],
        internship_expectations=career.internship_expectations,
        progression_pathways=career.progression_pathways_json or [],
    )
