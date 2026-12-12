from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.assessment import SkillEvidence, StudentSkill
from app.models.career import Skill
from app.models.user import User
from app.schemas.quiz import RecalculationDiffResponse
from app.schemas.skill import (
    EvidenceCreateRequest,
    EvidenceResponse,
    SkillClaimsUpdateRequest,
    StudentSkillStateResponse,
)
from app.services.analysis_service import (
    record_recalculation_snapshot,
    run_gap_analysis_for_user,
)

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=list[StudentSkillStateResponse])
def list_student_skills(
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StudentSkillStateResponse]:
    career, analysis, _ = run_gap_analysis_for_user(db, current_user, career_slug)
    desc_by_slug = {req.skill.slug: req.skill.description for req in career.requirements}

    return [
        StudentSkillStateResponse(
            skill_slug=s.skill_slug,
            skill_name=s.skill_name,
            category=s.category,
            description=desc_by_slug.get(s.skill_slug, ""),
            required_level=s.required_level,
            importance_weight=s.importance_weight,
            claimed_level=s.claimed_level,
            effective_level=s.effective_level,
            confidence=s.confidence,
            confidence_tier=s.confidence_tier,
            best_quiz_score=s.best_quiz_score,
            has_project_url=s.has_project_url,
            has_completed_task=s.has_completed_task,
            is_locked=s.is_locked,
            lock_reason=s.lock_reason,
        )
        for s in analysis.skills
    ]


@router.put("")
def update_claimed_skills(
    payload: SkillClaimsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    slugs = {item.skill_slug for item in payload.claims}
    skills = db.scalars(select(Skill).where(Skill.slug.in_(slugs))).all()
    skill_by_slug = {s.slug: s for s in skills}

    missing = slugs - set(skill_by_slug.keys())
    if missing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown skill(s): {', '.join(sorted(missing))}",
        )

    before = None
    if current_user.profile and current_user.profile.target_career_slug:
        _, before, _ = run_gap_analysis_for_user(db, current_user)

    for item in payload.claims:
        skill = skill_by_slug[item.skill_slug]
        existing = db.scalar(
            select(StudentSkill).where(
                StudentSkill.user_id == current_user.id,
                StudentSkill.skill_id == skill.id,
            )
        )
        if existing is None:
            db.add(
                StudentSkill(
                    user_id=current_user.id,
                    skill_id=skill.id,
                    claimed_level=item.claimed_level,
                )
            )
        else:
            existing.claimed_level = item.claimed_level

    db.commit()

    diff_payload = None
    if before is not None:
        _, diff = record_recalculation_snapshot(
            db,
            current_user,
            before,
            event_type="skill_assessment_updated",
            event_summary=f"Updated claimed levels for {len(payload.claims)} skill(s)",
        )
        if diff is not None:
            diff_payload = RecalculationDiffResponse(**diff.__dict__).model_dump()

    return {"updated": len(payload.claims), "diff": diff_payload}


@router.get("/evidence", response_model=list[EvidenceResponse])
def list_evidence(
    skill_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EvidenceResponse]:
    stmt = (
        select(SkillEvidence, Skill)
        .join(Skill, Skill.id == SkillEvidence.skill_id)
        .where(SkillEvidence.user_id == current_user.id)
        .order_by(SkillEvidence.created_at.desc())
    )
    if skill_slug:
        stmt = stmt.where(Skill.slug == skill_slug)

    rows = db.execute(stmt).all()
    return [
        EvidenceResponse(
            id=ev.id,
            skill_slug=skill.slug,
            skill_name=skill.name,
            evidence_type=ev.evidence_type,
            title=ev.title,
            url=ev.url,
            notes=ev.notes,
            is_demo=ev.is_demo,
            created_at=ev.created_at,
        )
        for ev, skill in rows
    ]


@router.post("/evidence", status_code=status.HTTP_201_CREATED)
def add_project_evidence(
    payload: EvidenceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    skill = db.scalar(select(Skill).where(Skill.slug == payload.skill_slug))
    if skill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill not found.",
        )

    before = None
    if current_user.profile and current_user.profile.target_career_slug:
        _, before, _ = run_gap_analysis_for_user(db, current_user)

    evidence = SkillEvidence(
        user_id=current_user.id,
        skill_id=skill.id,
        evidence_type="project_url",
        title=payload.title,
        url=str(payload.url),
        notes=payload.notes.strip() if payload.notes else None,
        is_demo=False,
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)

    diff_payload = None
    if before is not None:
        _, diff = record_recalculation_snapshot(
            db,
            current_user,
            before,
            event_type="project_evidence_added",
            event_summary=f"Attached project evidence '{payload.title}' for {skill.name}",
        )
        if diff is not None:
            diff_payload = RecalculationDiffResponse(**diff.__dict__).model_dump()

    return {
        "evidence": EvidenceResponse(
            id=evidence.id,
            skill_slug=skill.slug,
            skill_name=skill.name,
            evidence_type=evidence.evidence_type,
            title=evidence.title,
            url=evidence.url,
            notes=evidence.notes,
            is_demo=evidence.is_demo,
            created_at=evidence.created_at,
        ).model_dump(),
        "diff": diff_payload,
    }


@router.delete("/evidence/{evidence_id}", status_code=status.HTTP_200_OK)
def delete_evidence(
    evidence_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    evidence = db.scalar(
        select(SkillEvidence).where(
            SkillEvidence.id == evidence_id,
            SkillEvidence.user_id == current_user.id,
        )
    )
    if evidence is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence item not found.",
        )

    db.delete(evidence)
    db.commit()
    return {"message": "Evidence removed"}
