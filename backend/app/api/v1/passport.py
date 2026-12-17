import re
from collections import defaultdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.engine.competency import compute_evidence_confidence
from app.models.achievements import AchievementDefinition, UserAchievement, UserPoints, UserStreak
from app.models.assessment import QuizAttempt, SkillEvidence, StudentSkill
from app.models.career import Skill
from app.models.credentials import CredentialRecord
from app.models.lab_and_placement import ProjectSubmission
from app.models.passport import Certificate, PassportEvidence, PassportSkill, SkillPassport
from app.models.roadmap import ProgressHistory, RoadmapTask
from app.models.student_projects import ProjectEvidence, ProjectSkill, StudentProject
from app.models.user import User
from app.schemas.passport import (
    CertificateCreateRequest,
    CertificateResponse,
    PassportAchievementSummary,
    PassportAnalytics,
    PassportEvidenceAttachRequest,
    PassportEvidenceItem,
    PassportProjectSummary,
    PassportResponse,
    PassportSkillItem,
    PassportSkillsDetailResponse,
    PassportUpdateRequest,
    PublicPassportResponse,
)
from app.services.achievement_service import record_learning_activity
from app.services.credential_service import issue_or_get_credential

router = APIRouter(prefix="/passport", tags=["passport"])


def _slugify_name(name: str, user_id: UUID) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "student"
    return f"{base[:40]}-{str(user_id)[:8]}"


def _sync_passport_skills(db: Session, user: User, passport: SkillPassport) -> list[PassportSkillItem]:
    """Derive and synchronize real PassportSkill entries from StudentSkill, quizzes, and approved evidence."""
    claimed_rows = db.scalars(
        select(StudentSkill).where(StudentSkill.user_id == user.id)
    ).all()
    claimed_by_skill = {r.skill_id: r.claimed_level for r in claimed_rows}

    evidence_rows = db.scalars(
        select(SkillEvidence).where(SkillEvidence.user_id == user.id)
    ).all()
    ev_types_by_skill: dict[UUID, set[str]] = defaultdict(set)
    for ev in evidence_rows:
        ev_types_by_skill[ev.skill_id].add(ev.evidence_type)

    quiz_rows = db.execute(
        select(QuizAttempt.skill_id, func.max(QuizAttempt.score_percent))
        .where(QuizAttempt.user_id == user.id)
        .group_by(QuizAttempt.skill_id)
    ).all()
    best_quiz_by_skill = {sid: float(score) for sid, score in quiz_rows}

    completed_roadmap_skills = set(
        db.scalars(
            select(RoadmapTask.skill_id).where(
                RoadmapTask.user_id == user.id,
                RoadmapTask.is_completed.is_(True),
            )
        ).all()
    )

    # Also include skills mapped on student projects
    proj_skill_rows = db.scalars(
        select(ProjectSkill.skill_id)
        .join(StudentProject, StudentProject.id == ProjectSkill.project_id)
        .where(StudentProject.user_id == user.id)
    ).all()

    relevant_skill_ids = (
        set(claimed_by_skill.keys())
        | set(ev_types_by_skill.keys())
        | set(best_quiz_by_skill.keys())
        | completed_roadmap_skills
        | set(proj_skill_rows)
    )
    if not relevant_skill_ids:
        return []

    skills = db.scalars(
        select(Skill).where(Skill.id.in_(relevant_skill_ids)).order_by(Skill.name)
    ).all()
    existing_ps = {
        ps.skill_id: ps
        for ps in db.scalars(
            select(PassportSkill).where(PassportSkill.passport_id == passport.id)
        ).all()
    }

    items: list[PassportSkillItem] = []
    for sk in skills:
        ev_types = ev_types_by_skill[sk.id]
        has_task = ("task_completed" in ev_types) or (sk.id in completed_roadmap_skills)
        has_project = "project_url" in ev_types
        best_quiz = best_quiz_by_skill.get(sk.id)
        claimed = claimed_by_skill.get(sk.id, 0)

        conf, tier = compute_evidence_confidence(has_task, has_project, best_quiz)
        is_verified = (best_quiz is not None and best_quiz >= 70.0) or has_project

        # Compute realistic competency level: verified tiers use quiz/project evidence; self-declared remains capped
        if best_quiz is not None and best_quiz >= 90.0:
            level = max(claimed, 4) if claimed > 0 else 4
            source = "verified_quiz"
        elif best_quiz is not None and best_quiz >= 70.0:
            level = min(max(claimed, 3), 3) if claimed > 0 else 3
            source = "verified_quiz"
        elif has_project:
            level = max(min(claimed, 3), 2)
            source = "approved_project"
        elif has_task:
            level = max(min(claimed, 2), 1)
            source = "assessment"
        else:
            level = claimed
            source = "self_declared"

        ps = existing_ps.get(sk.id)
        if ps is None:
            ps = PassportSkill(
                passport_id=passport.id,
                skill_id=sk.id,
                competency_level=level,
                source=source,
            )
            db.add(ps)
            db.flush()
        elif ps.competency_level != level or ps.source != source:
            ps.competency_level = level
            ps.source = source

        items.append(
            PassportSkillItem(
                skill_id=sk.id,
                skill_slug=sk.slug,
                skill_name=sk.name,
                category=sk.category,
                competency_level=level,
                source=source,
                confidence=conf,
                is_verified=is_verified,
                updated_at=ps.updated_at,
            )
        )

    db.commit()
    return items


def _ensure_passport(db: Session, user: User) -> SkillPassport:
    passport = db.scalar(select(SkillPassport).where(SkillPassport.user_id == user.id))
    if passport is not None:
        return passport

    base_slug = _slugify_name(user.full_name, user.id)
    slug = base_slug
    counter = 1
    while db.scalar(select(SkillPassport.id).where(SkillPassport.slug == slug)) is not None:
        slug = f"{base_slug}-{counter}"
        counter += 1

    profile = user.profile
    passport = SkillPassport(
        user_id=user.id,
        slug=slug,
        visibility="private",
        headline=(
            f"{profile.degree or 'Student'} · {profile.department or 'CAMPUS 360'}".strip(" ·")
            if profile
            else "CAMPUS 360 Student"
        ),
        summary=(profile.career_goals or "") if profile else "",
        university=profile.college if profile else None,
        department=profile.department if profile else None,
        academic_year=profile.academic_year if profile else None,
        career_interests=profile.career_goals if profile else None,
        technical_interests=profile.interests if profile else None,
    )
    db.add(passport)
    db.commit()
    db.refresh(passport)
    return passport


def _build_passport_payload(
    db: Session, user: User, passport: SkillPassport, *, include_private: bool
) -> dict:
    skills = _sync_passport_skills(db, user, passport)

    certs = db.scalars(
        select(Certificate)
        .where(Certificate.user_id == user.id)
        .order_by(Certificate.issue_date.desc().nulls_last(), Certificate.created_at.desc())
    ).all()

    curated_rows = db.execute(
        select(PassportEvidence, SkillEvidence, Skill)
        .join(SkillEvidence, SkillEvidence.id == PassportEvidence.evidence_id)
        .join(Skill, Skill.id == PassportEvidence.skill_id)
        .where(PassportEvidence.user_id == user.id)
        .order_by(PassportEvidence.created_at.desc())
    ).all()
    evidence_items = [
        PassportEvidenceItem(
            id=pe.id,
            evidence_id=ev.id,
            skill_slug=sk.slug,
            skill_name=sk.name,
            evidence_type=ev.evidence_type,
            title=ev.title,
            url=ev.url,
            created_at=pe.created_at,
        )
        for pe, ev, sk in curated_rows
    ]

    projects = db.scalars(
        select(StudentProject)
        .where(StudentProject.user_id == user.id)
        .order_by(StudentProject.created_at.desc())
    ).all()
    proj_ids = [p.id for p in projects]
    proj_skills_map: dict[UUID, list[str]] = defaultdict(list)
    ev_counts_map: dict[UUID, tuple[int, int]] = {}
    if proj_ids:
        ps_rows = db.execute(
            select(ProjectSkill.project_id, Skill.name)
            .join(Skill, Skill.id == ProjectSkill.skill_id)
            .where(ProjectSkill.project_id.in_(proj_ids))
        ).all()
        for pid, sname in ps_rows:
            proj_skills_map[pid].append(sname)

        pe_rows = db.scalars(
            select(ProjectEvidence).where(ProjectEvidence.project_id.in_(proj_ids))
        ).all()
        approved_c: dict[UUID, int] = defaultdict(int)
        pending_c: dict[UUID, int] = defaultdict(int)
        for ev in pe_rows:
            if ev.status == "approved":
                approved_c[ev.project_id] += 1
            elif ev.status == "pending":
                pending_c[ev.project_id] += 1
        for pid in proj_ids:
            ev_counts_map[pid] = (approved_c[pid], pending_c[pid])

    project_summaries = [
        PassportProjectSummary(
            id=p.id,
            title=p.title,
            category=p.category,
            github_url=p.github_url,
            demo_url=p.demo_url,
            skills=proj_skills_map.get(p.id, []),
            approved_evidence_count=ev_counts_map.get(p.id, (0, 0))[0],
            pending_evidence_count=ev_counts_map.get(p.id, (0, 0))[1],
        )
        for p in projects
    ]

    verified_lab_count = (
        db.scalar(
            select(func.count(ProjectSubmission.id)).where(
                ProjectSubmission.user_id == user.id,
                ProjectSubmission.status == "verified",
            )
        )
        or 0
    )

    ach_rows = db.execute(
        select(UserAchievement, AchievementDefinition)
        .join(AchievementDefinition, AchievementDefinition.id == UserAchievement.achievement_id)
        .where(UserAchievement.user_id == user.id)
        .order_by(UserAchievement.earned_at.desc())
    ).all()
    achievements = [
        PassportAchievementSummary(
            slug=defn.slug,
            name=defn.name,
            description=defn.description,
            category=defn.category,
            points=defn.points,
            earned_at=ua.earned_at,
        )
        for ua, defn in ach_rows
    ]

    points_row = db.scalar(select(UserPoints).where(UserPoints.user_id == user.id))
    streak_row = db.scalar(select(UserStreak).where(UserStreak.user_id == user.id))

    dist = {"level_0": 0, "level_1": 0, "level_2": 0, "level_3": 0, "level_4": 0}
    for s in skills:
        key = f"level_{max(0, min(4, s.competency_level))}"
        dist[key] += 1

    completed_projects = len(
        [p for p in projects if p.completion_date is not None or ev_counts_map.get(p.id, (0, 0))[0] > 0]
    ) + int(verified_lab_count)

    analytics = PassportAnalytics(
        total_skills_assessed=len(skills),
        verified_skills_count=sum(1 for s in skills if s.is_verified),
        competency_distribution=dist,
        projects_completed=completed_projects,
        certificates_earned=len(certs),
        achievements_earned=len(achievements),
        total_points=int(points_row.total_points) if points_row else 0,
        current_streak=int(streak_row.current_streak) if streak_row else 0,
    )

    cert_items = [
        CertificateResponse(
            id=c.id,
            title=c.title,
            issuer=c.issuer,
            issue_date=c.issue_date,
            credential_id=c.credential_id,
            file_url=c.file_url,
            verification_status=c.verification_status,
            created_at=c.created_at,
        )
        for c in certs
    ]

    base = {
        "full_name": user.full_name,
        "slug": passport.slug,
        "visibility": passport.visibility,
        "headline": passport.headline,
        "summary": passport.summary,
        "avatar_url": passport.avatar_url,
        "university": passport.university or (user.profile.college if user.profile else None),
        "department": passport.department or (user.profile.department if user.profile else None),
        "academic_year": passport.academic_year or (user.profile.academic_year if user.profile else None),
        "career_interests": passport.career_interests or (user.profile.career_goals if user.profile else None),
        "technical_interests": passport.technical_interests or (user.profile.interests if user.profile else None),
        "skills": skills,
        "certificates": cert_items,
        "evidence": evidence_items,
        "projects": project_summaries,
        "achievements": achievements,
        "analytics": analytics,
        "updated_at": passport.updated_at,
    }
    if include_private:
        base["id"] = passport.id
        base["user_id"] = user.id
        base["email"] = user.email
    return base


@router.get("/me", response_model=PassportResponse)
def get_my_passport(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PassportResponse:
    passport = _ensure_passport(db, current_user)
    payload = _build_passport_payload(db, current_user, passport, include_private=True)
    return PassportResponse(**payload)


@router.patch("/me", response_model=PassportResponse)
def update_my_passport(
    payload: PassportUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PassportResponse:
    passport = _ensure_passport(db, current_user)

    if payload.slug is not None and payload.slug != passport.slug:
        conflict = db.scalar(
            select(SkillPassport.id).where(
                SkillPassport.slug == payload.slug,
                SkillPassport.id != passport.id,
            )
        )
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This passport slug is already taken. Please choose another.",
            )
        passport.slug = payload.slug

    if payload.visibility is not None:
        passport.visibility = payload.visibility
    if payload.headline is not None:
        passport.headline = payload.headline.strip()
    if payload.summary is not None:
        passport.summary = payload.summary.strip()
    if "avatar_url" in payload.model_fields_set:
        passport.avatar_url = str(payload.avatar_url) if payload.avatar_url else None
    if "university" in payload.model_fields_set:
        passport.university = payload.university.strip() if payload.university else None
    if "department" in payload.model_fields_set:
        passport.department = payload.department.strip() if payload.department else None
    if "academic_year" in payload.model_fields_set:
        passport.academic_year = payload.academic_year
    if "career_interests" in payload.model_fields_set:
        passport.career_interests = payload.career_interests.strip() if payload.career_interests else None
    if "technical_interests" in payload.model_fields_set:
        passport.technical_interests = (
            payload.technical_interests.strip() if payload.technical_interests else None
        )

    db.commit()
    db.refresh(passport)
    data = _build_passport_payload(db, current_user, passport, include_private=True)
    return PassportResponse(**data)


@router.get("/me/skills", response_model=PassportSkillsDetailResponse)
def get_my_passport_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PassportSkillsDetailResponse:
    passport = _ensure_passport(db, current_user)
    skills = _sync_passport_skills(db, current_user, passport)

    history_rows = db.scalars(
        select(ProgressHistory)
        .where(ProgressHistory.user_id == current_user.id)
        .order_by(ProgressHistory.created_at.desc())
        .limit(20)
    ).all()
    history = [
        {
            "event_type": h.event_type,
            "event_summary": h.event_summary,
            "claimed_coverage": h.claimed_coverage,
            "evidenced_coverage": h.evidenced_coverage,
            "created_at": h.created_at.isoformat(),
        }
        for h in history_rows
    ]

    ev_rows = db.execute(
        select(SkillEvidence, Skill)
        .join(Skill, Skill.id == SkillEvidence.skill_id)
        .where(SkillEvidence.user_id == current_user.id)
        .order_by(SkillEvidence.created_at.desc())
    ).all()
    available_evidence = [
        {
            "id": str(ev.id),
            "skill_slug": sk.slug,
            "skill_name": sk.name,
            "evidence_type": ev.evidence_type,
            "title": ev.title,
            "url": ev.url,
            "created_at": ev.created_at.isoformat(),
        }
        for ev, sk in ev_rows
    ]

    return PassportSkillsDetailResponse(
        skills=skills,
        improvement_history=history,
        available_evidence=available_evidence,
    )


@router.post("/me/certificates", response_model=CertificateResponse, status_code=status.HTTP_201_CREATED)
def add_certificate(
    payload: CertificateCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CertificateResponse:
    _ensure_passport(db, current_user)
    cert = Certificate(
        user_id=current_user.id,
        title=payload.title,
        issuer=payload.issuer,
        issue_date=payload.issue_date,
        credential_id=payload.credential_id.strip() if payload.credential_id else None,
        file_url=str(payload.file_url) if payload.file_url else None,
        verification_status="pending",
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)

    issue_or_get_credential(
        db,
        user_id=current_user.id,
        credential_type="certificate",
        reference_id=cert.id,
        title=cert.title,
        issuer_name=cert.issuer,
        description=f"Uploaded certificate from {cert.issuer}",
        initial_status="pending",
    )
    db.commit()

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=30,
        reason=f"Added certificate: {cert.title}",
        reference_type="certificate",
        reference_id=str(cert.id),
        idempotency_key=f"cert:{cert.id}",
    )

    return CertificateResponse(
        id=cert.id,
        title=cert.title,
        issuer=cert.issuer,
        issue_date=cert.issue_date,
        credential_id=cert.credential_id,
        file_url=cert.file_url,
        verification_status=cert.verification_status,
        created_at=cert.created_at,
    )


@router.delete("/me/certificates/{cert_id}")
def delete_certificate(
    cert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    cert = db.scalar(
        select(Certificate).where(
            Certificate.id == cert_id,
            Certificate.user_id == current_user.id,
        )
    )
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    cred = db.scalar(
        select(CredentialRecord).where(
            CredentialRecord.user_id == current_user.id,
            CredentialRecord.credential_type == "certificate",
            CredentialRecord.reference_id == cert.id,
        )
    )
    if cred is not None:
        db.delete(cred)
    db.delete(cert)
    db.commit()
    return {"message": "Certificate removed"}


@router.post("/me/evidence", response_model=PassportEvidenceItem, status_code=status.HTTP_201_CREATED)
def attach_passport_evidence(
    payload: PassportEvidenceAttachRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PassportEvidenceItem:
    ev = db.scalar(
        select(SkillEvidence).where(
            SkillEvidence.id == payload.evidence_id,
            SkillEvidence.user_id == current_user.id,
        )
    )
    if ev is None:
        raise HTTPException(status_code=404, detail="Evidence item not found.")

    existing = db.scalar(
        select(PassportEvidence).where(
            PassportEvidence.user_id == current_user.id,
            PassportEvidence.evidence_id == ev.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Evidence already attached to passport.")

    skill = db.scalar(select(Skill).where(Skill.id == ev.skill_id))
    assert skill is not None

    pe = PassportEvidence(
        user_id=current_user.id,
        skill_id=skill.id,
        evidence_id=ev.id,
    )
    db.add(pe)
    db.commit()
    db.refresh(pe)
    return PassportEvidenceItem(
        id=pe.id,
        evidence_id=ev.id,
        skill_slug=skill.slug,
        skill_name=skill.name,
        evidence_type=ev.evidence_type,
        title=ev.title,
        url=ev.url,
        created_at=pe.created_at,
    )


@router.delete("/me/evidence/{passport_evidence_id}")
def detach_passport_evidence(
    passport_evidence_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    pe = db.scalar(
        select(PassportEvidence).where(
            PassportEvidence.id == passport_evidence_id,
            PassportEvidence.user_id == current_user.id,
        )
    )
    if pe is None:
        raise HTTPException(status_code=404, detail="Passport evidence link not found.")
    db.delete(pe)
    db.commit()
    return {"message": "Evidence detached from passport"}


@router.get("/{slug}", response_model=PublicPassportResponse)
def get_public_passport(
    slug: str,
    db: Session = Depends(get_db),
) -> PublicPassportResponse:
    """Public passport view: only accessible when visibility == 'public'; never exposes private PII."""
    passport = db.scalar(
        select(SkillPassport).where(
            SkillPassport.slug == slug.strip().lower(),
            SkillPassport.visibility == "public",
        )
    )
    if passport is None:
        raise HTTPException(status_code=404, detail="Public passport not found.")

    user = db.scalar(select(User).where(User.id == passport.user_id, User.is_active.is_(True)))
    if user is None:
        raise HTTPException(status_code=404, detail="Public passport not found.")

    data = _build_passport_payload(db, user, passport, include_private=False)
    return PublicPassportResponse(**data)
