from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.career import Skill
from app.models.lab_and_placement import (
    InterviewPrompt,
    JobApplication,
    LabProject,
    ProjectSubmission,
    ResumeProfile,
)
from app.models.user import User
from app.schemas.lab_placement import (
    InterviewPromptResponse,
    JdMatchRequest,
    JdMatchResponse,
    JobApplicationCreateRequest,
    JobApplicationResponse,
    JobApplicationUpdateRequest,
    ResumeProfileResponse,
    ResumeProfileUpdateRequest,
)
from app.services.analysis_service import run_gap_analysis_for_user

router = APIRouter(prefix="/placement", tags=["placement"])


def _get_or_create_resume(db: Session, user: User) -> ResumeProfile:
    resume = db.scalar(select(ResumeProfile).where(ResumeProfile.user_id == user.id))
    if resume is not None:
        return resume
    education = []
    if user.profile and user.profile.college:
        education.append(
            {
                "institution": user.profile.college,
                "degree": user.profile.degree or "",
                "department": user.profile.department or "",
            }
        )
    resume = ResumeProfile(
        user_id=user.id,
        headline=f"{user.profile.degree or 'Student'} · {user.profile.department or 'CAMPUS 360'}".strip()
        if user.profile
        else "Student",
        summary=user.profile.career_goals or "" if user.profile else "",
        education_json=education,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def _build_resume_response(db: Session, user: User, resume: ResumeProfile) -> ResumeProfileResponse:
    verified_skills: list[dict] = []
    if user.profile and user.profile.target_career_slug:
        _, analysis, _ = run_gap_analysis_for_user(db, user)
        verified_skills = [
            {
                "skill_name": s.skill_name,
                "effective_level": s.effective_level,
                "confidence": s.confidence,
            }
            for s in analysis.skills
            if s.confidence >= 0.8 or s.effective_level >= 2
        ]

    verified_proj_rows = db.execute(
        select(ProjectSubmission, LabProject)
        .join(LabProject, LabProject.id == ProjectSubmission.project_id)
        .where(
            ProjectSubmission.user_id == user.id,
            ProjectSubmission.status == "verified",
        )
    ).all()
    verified_projects = [
        {
            "title": proj.title,
            "discipline": proj.discipline_name,
            "artifact_url": sub.artifact_url,
            "score_percent": sub.score_percent,
        }
        for sub, proj in verified_proj_rows
    ]

    return ResumeProfileResponse(
        full_name=user.full_name,
        email=user.email,
        headline=resume.headline,
        summary=resume.summary,
        education=resume.education_json or [],
        experience=resume.experience_json or [],
        achievements=resume.achievements_json or [],
        verified_skills=verified_skills,
        verified_projects=verified_projects,
        updated_at=resume.updated_at,
    )


@router.get("/resume", response_model=ResumeProfileResponse)
def get_resume(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeProfileResponse:
    resume = _get_or_create_resume(db, current_user)
    return _build_resume_response(db, current_user, resume)


@router.put("/resume", response_model=ResumeProfileResponse)
def update_resume(
    payload: ResumeProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeProfileResponse:
    resume = _get_or_create_resume(db, current_user)
    resume.headline = payload.headline.strip()
    resume.summary = payload.summary.strip()
    resume.education_json = payload.education
    resume.experience_json = payload.experience
    resume.achievements_json = payload.achievements
    db.commit()
    db.refresh(resume)
    return _build_resume_response(db, current_user, resume)


@router.post("/jd-match", response_model=JdMatchResponse)
def match_job_description(
    payload: JdMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JdMatchResponse:
    jd_lower = payload.job_description.lower()
    all_skills = db.scalars(select(Skill)).all()

    ev_by_slug: dict[str, tuple[int, float]] = {}
    if current_user.profile and current_user.profile.target_career_slug:
        _, analysis, _ = run_gap_analysis_for_user(db, current_user)
        ev_by_slug = {s.skill_slug: (s.effective_level, s.confidence) for s in analysis.skills}

    matched: list[dict] = []
    missing: list[dict] = []
    for sk in all_skills:
        tokens = [
            tok.strip().lower()
            for tok in sk.name.replace("&", " ").replace("/", " ").replace("(", " ").replace(")", " ").split()
            if len(tok.strip()) >= 3
        ]
        slug_words = [w for w in sk.slug.split("-") if len(w) >= 3]
        keywords = set(tokens + slug_words)
        if sk.name.lower() in jd_lower or any(kw in jd_lower for kw in keywords):
            eff, conf = ev_by_slug.get(sk.slug, (0, 0.3))
            entry = {
                "skill_slug": sk.slug,
                "skill_name": sk.name,
                "effective_level": eff,
                "confidence": conf,
            }
            if eff >= 2:
                matched.append(entry)
            else:
                missing.append(entry)

    total = len(matched) + len(missing)
    ratio = round((len(matched) / total) * 100.0, 1) if total > 0 else 0.0
    return JdMatchResponse(
        matched_skills=matched,
        missing_skills=missing,
        match_ratio_percent=ratio,
    )


@router.get("/interview-prompts", response_model=list[InterviewPromptResponse])
def list_interview_prompts(
    domain_slug: str | None = Query(default=None),
    prompt_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[InterviewPromptResponse]:
    stmt = select(InterviewPrompt)
    if domain_slug:
        stmt = stmt.where(InterviewPrompt.domain_slug == domain_slug)
    if prompt_type:
        stmt = stmt.where(InterviewPrompt.prompt_type == prompt_type)
    rows = db.scalars(stmt).all()
    return [
        InterviewPromptResponse(
            id=r.id,
            domain_slug=r.domain_slug,
            discipline_name=r.discipline_name,
            prompt_type=r.prompt_type,
            prompt=r.prompt,
            guidance=r.guidance,
            rubric_points=r.rubric_points_json or [],
        )
        for r in rows
    ]


@router.get("/applications", response_model=list[JobApplicationResponse])
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobApplicationResponse]:
    rows = db.scalars(
        select(JobApplication)
        .where(JobApplication.user_id == current_user.id)
        .order_by(JobApplication.created_at.desc())
    ).all()
    return [
        JobApplicationResponse(
            id=r.id,
            company_name=r.company_name,
            role_title=r.role_title,
            career_slug=r.career_slug,
            source_url=r.source_url,
            status=r.status,
            applied_date=r.applied_date,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/applications", response_model=JobApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: JobApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobApplicationResponse:
    app_row = JobApplication(
        user_id=current_user.id,
        company_name=payload.company_name.strip(),
        role_title=payload.role_title.strip(),
        career_slug=payload.career_slug,
        source_url=str(payload.source_url) if payload.source_url else None,
        status=payload.status,
        applied_date=payload.applied_date,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return JobApplicationResponse(
        id=app_row.id,
        company_name=app_row.company_name,
        role_title=app_row.role_title,
        career_slug=app_row.career_slug,
        source_url=app_row.source_url,
        status=app_row.status,
        applied_date=app_row.applied_date,
        notes=app_row.notes,
        created_at=app_row.created_at,
    )


@router.patch("/applications/{app_id}", response_model=JobApplicationResponse)
def update_application(
    app_id: UUID,
    payload: JobApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobApplicationResponse:
    row = db.scalar(
        select(JobApplication).where(
            JobApplication.id == app_id,
            JobApplication.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    if payload.status is not None:
        row.status = payload.status
    if "notes" in payload.model_fields_set:
        row.notes = payload.notes.strip() if payload.notes else None
    if "applied_date" in payload.model_fields_set:
        row.applied_date = payload.applied_date
    db.commit()
    db.refresh(row)
    return JobApplicationResponse(
        id=row.id,
        company_name=row.company_name,
        role_title=row.role_title,
        career_slug=row.career_slug,
        source_url=row.source_url,
        status=row.status,
        applied_date=row.applied_date,
        notes=row.notes,
        created_at=row.created_at,
    )


@router.delete("/applications/{app_id}")
def delete_application(
    app_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.scalar(
        select(JobApplication).where(
            JobApplication.id == app_id,
            JobApplication.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(row)
    db.commit()
    return {"message": "Application deleted"}
