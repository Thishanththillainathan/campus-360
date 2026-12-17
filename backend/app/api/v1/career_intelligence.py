"""API routes for Module 9: Career Intelligence & Readiness."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.career import CareerPath, Skill
from app.models.credentials import CareerReadinessSnapshot
from app.models.ecosystem import AuditLog
from app.models.roadmap import StudentTask
from app.models.user import User
from app.services.career_intelligence_service import (
    calculate_career_intelligence,
    get_or_create_readiness_config,
)

router = APIRouter(prefix="/career-intelligence", tags=["career-intelligence"])

ADMIN_ROLES = ("admin", "super_admin", "institution_admin", "campus_admin")


class ReadinessWeightsUpdateRequest(BaseModel):
    weight_verified_skills: float = Field(..., ge=0.0, le=1.0)
    weight_assessments: float = Field(..., ge=0.0, le=1.0)
    weight_projects: float = Field(..., ge=0.0, le=1.0)
    weight_certificates: float = Field(..., ge=0.0, le=1.0)
    weight_placement: float = Field(..., ge=0.0, le=1.0)
    weight_roadmap: float = Field(..., ge=0.0, le=1.0)


@router.get("/weights")
def get_readiness_weights(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    cfg = get_or_create_readiness_config(db)
    return {
        "config_key": cfg.config_key,
        "weight_verified_skills": cfg.weight_verified_skills,
        "weight_assessments": cfg.weight_assessments,
        "weight_projects": cfg.weight_projects,
        "weight_certificates": cfg.weight_certificates,
        "weight_placement": cfg.weight_placement,
        "weight_roadmap": cfg.weight_roadmap,
        "updated_at": cfg.updated_at.isoformat(),
    }


@router.put("/weights")
def update_readiness_weights(
    payload: ReadinessWeightsUpdateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    total = (
        payload.weight_verified_skills
        + payload.weight_assessments
        + payload.weight_projects
        + payload.weight_certificates
        + payload.weight_placement
        + payload.weight_roadmap
    )
    if total <= 0:
        raise HTTPException(status_code=400, detail="At least one weight must be greater than zero.")

    cfg = get_or_create_readiness_config(db)
    cfg.weight_verified_skills = round(payload.weight_verified_skills / total, 4)
    cfg.weight_assessments = round(payload.weight_assessments / total, 4)
    cfg.weight_projects = round(payload.weight_projects / total, 4)
    cfg.weight_certificates = round(payload.weight_certificates / total, 4)
    cfg.weight_placement = round(payload.weight_placement / total, 4)
    cfg.weight_roadmap = round(payload.weight_roadmap / total, 4)
    cfg.updated_by = actor.id
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="readiness_weights_updated",
            resource_type="career_readiness_config",
            resource_id=str(cfg.id),
            institution_id=actor.institution_id,
            details_json={"config_key": cfg.config_key},
        )
    )
    db.commit()
    db.refresh(cfg)
    return {
        "config_key": cfg.config_key,
        "weight_verified_skills": cfg.weight_verified_skills,
        "weight_assessments": cfg.weight_assessments,
        "weight_projects": cfg.weight_projects,
        "weight_certificates": cfg.weight_certificates,
        "weight_placement": cfg.weight_placement,
        "weight_roadmap": cfg.weight_roadmap,
    }


@router.get("/me")
def get_my_career_intelligence(
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    has_snapshot = db.scalar(
        select(CareerReadinessSnapshot.id)
        .where(CareerReadinessSnapshot.user_id == current_user.id)
        .limit(1)
    )
    return calculate_career_intelligence(
        db,
        current_user,
        career_slug,
        save_snapshot=(has_snapshot is None),
        trigger_source="initial_evaluation",
    )


@router.post("/recalculate")
def recalculate_my_readiness(
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return calculate_career_intelligence(
        db,
        current_user,
        career_slug,
        save_snapshot=True,
        trigger_source="manual_recalculation",
    )


@router.get("/history")
def get_readiness_history(
    career_slug: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = select(CareerReadinessSnapshot, CareerPath).join(
        CareerPath, CareerPath.id == CareerReadinessSnapshot.career_id
    ).where(CareerReadinessSnapshot.user_id == current_user.id)
    if career_slug:
        stmt = stmt.where(CareerPath.slug == career_slug)
    rows = db.execute(
        stmt.order_by(CareerReadinessSnapshot.created_at.desc()).limit(limit)
    ).all()
    return [
        {
            "id": str(snap.id),
            "career_slug": car.slug,
            "career_title": car.title,
            "total_score": snap.total_score,
            "verified_skills_score": snap.verified_skills_score,
            "assessments_score": snap.assessments_score,
            "projects_score": snap.projects_score,
            "certificates_score": snap.certificates_score,
            "placement_score": snap.placement_score,
            "roadmap_score": snap.roadmap_score,
            "trigger_source": snap.trigger_source,
            "created_at": snap.created_at.isoformat(),
        }
        for snap, car in rows
    ]


@router.post("/gaps/{skill_slug}/add-to-planner", status_code=status.HTTP_201_CREATED)
def add_career_gap_to_planner(
    skill_slug: str,
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    skill = db.scalar(select(Skill).where(Skill.slug == skill_slug))
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found.")

    career_title = "Target Career"
    chosen_slug = career_slug or (current_user.profile.target_career_slug if current_user.profile else None)
    if chosen_slug:
        career = db.scalar(select(CareerPath).where(CareerPath.slug == chosen_slug))
        if career:
            career_title = career.title

    title = f"Build & verify {skill.name} for {career_title}"
    existing = db.scalar(
        select(StudentTask).where(
            StudentTask.user_id == current_user.id,
            StudentTask.title == title,
        )
    )
    if existing is not None:
        return {"id": str(existing.id), "title": existing.title, "already_exists": True}

    task = StudentTask(
        user_id=current_user.id,
        title=title[:200],
        notes=f"Complete assessment and attach project evidence for {skill.name}.",
        due_date=date.today() + timedelta(days=7),
        priority="high",
        status="todo",
        task_kind="study",
        subject=skill.category,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"id": str(task.id), "title": task.title, "already_exists": False}
