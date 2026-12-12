from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.session import get_db
from app.models.career import CareerPath
from app.models.ecosystem import AuditLog
from app.models.governance import (
    Campus,
    Cohort,
    CohortMembership,
    Institution,
    InstitutionCareerConfig,
    InstitutionCurriculumConfig,
)
from app.models.taxonomy import Discipline
from app.models.user import User
from app.schemas.governance import (
    CampusCreateRequest,
    CohortCreateRequest,
    CohortMemberAddRequest,
    InstitutionCareerConfigRequest,
    InstitutionCreateRequest,
    InstitutionCurriculumRequest,
)

router = APIRouter(prefix="/institutions", tags=["institutions"])

INST_STAFF_ROLES = ("faculty", "dept_admin", "institution_admin", "admin", "super_admin")


def _assert_tenant_access(user: User, institution_id: UUID) -> None:
    if user.role == "super_admin":
        return
    if user.institution_id != institution_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-institution access is forbidden.",
        )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_institution(
    payload: InstitutionCreateRequest,
    actor: User = Depends(require_roles("super_admin", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    if db.scalar(select(Institution).where(Institution.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="Institution slug already exists.")
    inst = Institution(
        slug=payload.slug,
        name=payload.name.strip(),
        institution_type=payload.institution_type,
        country=payload.country,
    )
    db.add(inst)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="institution_created",
            resource_type="institution",
            resource_id=str(inst.id),
            institution_id=inst.id,
        )
    )
    db.commit()
    db.refresh(inst)
    return {"id": str(inst.id), "slug": inst.slug, "name": inst.name}


@router.get("/{institution_id}/overview")
def get_institution_overview(
    institution_id: UUID,
    actor: User = Depends(require_roles(*INST_STAFF_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    _assert_tenant_access(actor, institution_id)
    inst = db.scalar(select(Institution).where(Institution.id == institution_id))
    if inst is None:
        raise HTTPException(status_code=404, detail="Institution not found.")

    campuses = db.scalars(select(Campus).where(Campus.institution_id == institution_id)).all()
    cohorts = db.scalars(select(Cohort).where(Cohort.institution_id == institution_id)).all()
    configs = db.execute(
        select(InstitutionCareerConfig, CareerPath)
        .join(CareerPath, CareerPath.id == InstitutionCareerConfig.career_id)
        .where(InstitutionCareerConfig.institution_id == institution_id)
    ).all()

    return {
        "id": str(inst.id),
        "slug": inst.slug,
        "name": inst.name,
        "campuses": [{"id": str(c.id), "name": c.name, "city": c.city} for c in campuses],
        "cohorts": [
            {
                "id": str(ch.id),
                "name": ch.name,
                "department_name": ch.department_name,
                "program_name": ch.program_name,
                "batch_year": ch.batch_year,
            }
            for ch in cohorts
        ],
        "featured_careers": [
            {"slug": cp.slug, "title": cp.title, "is_featured": cfg.is_featured}
            for cfg, cp in configs
        ],
    }


@router.post("/{institution_id}/campuses", status_code=status.HTTP_201_CREATED)
def add_campus(
    institution_id: UUID,
    payload: CampusCreateRequest,
    actor: User = Depends(require_roles("institution_admin", "admin", "super_admin")),
    db: Session = Depends(get_db),
) -> dict:
    _assert_tenant_access(actor, institution_id)
    campus = Campus(institution_id=institution_id, name=payload.name.strip(), city=payload.city.strip())
    db.add(campus)
    db.commit()
    db.refresh(campus)
    return {"id": str(campus.id), "name": campus.name, "city": campus.city}


@router.post("/{institution_id}/cohorts", status_code=status.HTTP_201_CREATED)
def add_cohort(
    institution_id: UUID,
    payload: CohortCreateRequest,
    actor: User = Depends(require_roles("dept_admin", "institution_admin", "admin", "super_admin")),
    db: Session = Depends(get_db),
) -> dict:
    _assert_tenant_access(actor, institution_id)
    cohort = Cohort(
        institution_id=institution_id,
        campus_id=payload.campus_id,
        department_name=payload.department_name.strip(),
        program_name=payload.program_name.strip(),
        batch_year=payload.batch_year,
        name=payload.name.strip(),
    )
    db.add(cohort)
    db.commit()
    db.refresh(cohort)
    return {"id": str(cohort.id), "name": cohort.name}


@router.post("/{institution_id}/cohorts/{cohort_id}/members", status_code=status.HTTP_201_CREATED)
def add_cohort_member(
    institution_id: UUID,
    cohort_id: UUID,
    payload: CohortMemberAddRequest,
    actor: User = Depends(require_roles("dept_admin", "institution_admin", "admin", "super_admin")),
    db: Session = Depends(get_db),
) -> dict:
    _assert_tenant_access(actor, institution_id)
    cohort = db.scalar(
        select(Cohort).where(Cohort.id == cohort_id, Cohort.institution_id == institution_id)
    )
    if cohort is None:
        raise HTTPException(status_code=404, detail="Cohort not found in this institution.")

    target_user = db.scalar(select(User).where(User.id == payload.user_id))
    if target_user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if target_user.institution_id not in (None, institution_id):
        raise HTTPException(status_code=403, detail="User belongs to another institution.")

    target_user.institution_id = institution_id
    existing = db.scalar(
        select(CohortMembership).where(
            CohortMembership.cohort_id == cohort_id,
            CohortMembership.user_id == payload.user_id,
        )
    )
    if existing is None:
        db.add(CohortMembership(cohort_id=cohort_id, user_id=payload.user_id, member_role=payload.member_role))
    db.commit()
    return {"added": True, "cohort_id": str(cohort_id), "user_id": str(payload.user_id)}


@router.post("/{institution_id}/careers", status_code=status.HTTP_201_CREATED)
def configure_institution_career(
    institution_id: UUID,
    payload: InstitutionCareerConfigRequest,
    actor: User = Depends(require_roles("institution_admin", "admin", "super_admin")),
    db: Session = Depends(get_db),
) -> dict:
    _assert_tenant_access(actor, institution_id)
    career = db.scalar(select(CareerPath).where(CareerPath.slug == payload.career_slug))
    if career is None:
        raise HTTPException(status_code=404, detail="Career path not found.")
    cfg = db.scalar(
        select(InstitutionCareerConfig).where(
            InstitutionCareerConfig.institution_id == institution_id,
            InstitutionCareerConfig.career_id == career.id,
        )
    )
    if cfg is None:
        cfg = InstitutionCareerConfig(
            institution_id=institution_id,
            career_id=career.id,
            is_featured=payload.is_featured,
            custom_notes=payload.custom_notes,
        )
        db.add(cfg)
    else:
        cfg.is_featured = payload.is_featured
        cfg.custom_notes = payload.custom_notes
    db.commit()
    return {"career_slug": career.slug, "is_featured": cfg.is_featured}


@router.get("/{institution_id}/curricula")
def list_institution_curricula(
    institution_id: UUID,
    actor: User = Depends(require_roles(*INST_STAFF_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    _assert_tenant_access(actor, institution_id)
    rows = db.scalars(
        select(InstitutionCurriculumConfig)
        .where(InstitutionCurriculumConfig.institution_id == institution_id)
        .order_by(InstitutionCurriculumConfig.custom_degree_name)
    ).all()
    return [
        {
            "id": str(r.id),
            "custom_degree_name": r.custom_degree_name,
            "custom_department_name": r.custom_department_name,
            "mapped_discipline_id": str(r.mapped_discipline_id) if r.mapped_discipline_id else None,
            "mapped_career_slug": r.mapped_career_slug,
            "curriculum_notes": r.curriculum_notes,
            "is_active": r.is_active,
        }
        for r in rows
    ]


@router.post("/{institution_id}/curricula", status_code=status.HTTP_201_CREATED)
def upsert_institution_curriculum(
    institution_id: UUID,
    payload: InstitutionCurriculumRequest,
    actor: User = Depends(require_roles("dept_admin", "institution_admin", "admin", "super_admin")),
    db: Session = Depends(get_db),
) -> dict:
    _assert_tenant_access(actor, institution_id)
    if payload.mapped_discipline_id is not None:
        if db.scalar(select(Discipline).where(Discipline.id == payload.mapped_discipline_id)) is None:
            raise HTTPException(status_code=404, detail="Mapped discipline not found.")
    if payload.mapped_career_slug is not None:
        if db.scalar(select(CareerPath).where(CareerPath.slug == payload.mapped_career_slug)) is None:
            raise HTTPException(status_code=404, detail="Mapped career path not found.")

    existing = db.scalar(
        select(InstitutionCurriculumConfig).where(
            InstitutionCurriculumConfig.institution_id == institution_id,
            InstitutionCurriculumConfig.custom_degree_name == payload.custom_degree_name.strip(),
            InstitutionCurriculumConfig.custom_department_name == payload.custom_department_name.strip(),
        )
    )
    if existing is None:
        existing = InstitutionCurriculumConfig(
            institution_id=institution_id,
            custom_degree_name=payload.custom_degree_name.strip(),
            custom_department_name=payload.custom_department_name.strip(),
            mapped_discipline_id=payload.mapped_discipline_id,
            mapped_career_slug=payload.mapped_career_slug,
            curriculum_notes=payload.curriculum_notes,
        )
        db.add(existing)
    else:
        existing.mapped_discipline_id = payload.mapped_discipline_id
        existing.mapped_career_slug = payload.mapped_career_slug
        existing.curriculum_notes = payload.curriculum_notes
    db.commit()
    db.refresh(existing)
    return {
        "id": str(existing.id),
        "custom_degree_name": existing.custom_degree_name,
        "custom_department_name": existing.custom_department_name,
        "mapped_career_slug": existing.mapped_career_slug,
    }
