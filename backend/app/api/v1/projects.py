from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import assert_reviewer_tenant_access, get_current_user, require_roles
from app.db.session import get_db
from app.email.notifications import notify_project_status, notify_project_submitted
from app.models.assessment import SkillEvidence
from app.models.career import Skill
from app.models.ecosystem import AuditLog
from app.models.lab_and_placement import LabProject, ProjectSubmission
from app.models.taxonomy import EducationDomain
from app.models.user import User
from app.schemas.lab_placement import (
    LabProjectResponse,
    ProjectSubmissionCreateRequest,
    ProjectSubmissionResponse,
    ProjectSubmissionReviewRequest,
)

router = APIRouter(prefix="/projects", tags=["projects"])

REVIEWER_ROLES = ("mentor", "faculty", "dept_admin", "institution_admin", "admin", "super_admin")


@router.get("", response_model=list[LabProjectResponse])
def list_lab_projects(
    domain_slug: str | None = Query(default=None),
    project_type: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[LabProjectResponse]:
    domains = {d.id: d for d in db.scalars(select(EducationDomain)).all()}
    stmt = select(LabProject).where(LabProject.is_active.is_(True)).order_by(LabProject.title)
    if project_type:
        stmt = stmt.where(LabProject.project_type == project_type)
    rows = db.scalars(stmt).all()
    q_lower = q.strip().lower() if q else None

    items: list[LabProjectResponse] = []
    for p in rows:
        dom = domains.get(p.domain_id) if p.domain_id else None
        if domain_slug and (dom is None or dom.slug != domain_slug):
            continue
        if q_lower and q_lower not in p.title.lower() and q_lower not in p.discipline_name.lower():
            continue
        items.append(
            LabProjectResponse(
                id=p.id,
                slug=p.slug,
                domain_slug=dom.slug if dom else None,
                domain_name=dom.name if dom else None,
                discipline_name=p.discipline_name,
                title=p.title,
                project_type=p.project_type,
                difficulty=p.difficulty,
                objectives=p.objectives_json or [],
                instructions=p.instructions,
                deliverables=p.deliverables_json or [],
                rubric=p.rubric_json or [],
                required_skills=p.required_skills_json or [],
                prerequisites=p.prerequisites_json or [],
                evidence_requirements=p.evidence_requirements,
                estimated_hours=p.estimated_hours,
            )
        )
    return items


@router.post("/submissions", response_model=ProjectSubmissionResponse, status_code=status.HTTP_201_CREATED)
def submit_project(
    payload: ProjectSubmissionCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectSubmissionResponse:
    project = db.scalar(
        select(LabProject).where(LabProject.id == payload.project_id, LabProject.is_active.is_(True))
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Lab project not found.")

    sub = ProjectSubmission(
        user_id=current_user.id,
        project_id=project.id,
        artifact_url=str(payload.artifact_url),
        summary_text=payload.summary_text.strip(),
        status="submitted",
    )
    db.add(sub)

    # Link as pending/unverified project URL evidence on the required skills
    if project.required_skills_json:
        skills = db.scalars(
            select(Skill).where(Skill.slug.in_(project.required_skills_json))
        ).all()
        for sk in skills:
            db.add(
                SkillEvidence(
                    user_id=current_user.id,
                    skill_id=sk.id,
                    evidence_type="project_url",
                    title=f"Lab Project (pending review): {project.title}",
                    url=str(payload.artifact_url),
                    is_demo=False,
                )
            )

    db.commit()
    db.refresh(sub)
    notify_project_submitted(
        db,
        student=current_user,
        submission_id=sub.id,
        project_title=project.title,
        discipline_name=project.discipline_name,
        background_tasks=background_tasks,
    )
    return ProjectSubmissionResponse(
        id=sub.id,
        project_id=project.id,
        project_slug=project.slug,
        project_title=project.title,
        project_type=project.project_type,
        discipline_name=project.discipline_name,
        artifact_url=sub.artifact_url,
        summary_text=sub.summary_text,
        status=sub.status,
        review_feedback=sub.review_feedback,
        score_percent=sub.score_percent,
        submitted_at=sub.submitted_at,
        reviewed_at=sub.reviewed_at,
    )


@router.get("/submissions", response_model=list[ProjectSubmissionResponse])
def list_my_project_submissions(
    verified_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectSubmissionResponse]:
    stmt = (
        select(ProjectSubmission, LabProject)
        .join(LabProject, LabProject.id == ProjectSubmission.project_id)
        .where(ProjectSubmission.user_id == current_user.id)
        .order_by(ProjectSubmission.submitted_at.desc())
    )
    if verified_only:
        stmt = stmt.where(ProjectSubmission.status == "verified")
    rows = db.execute(stmt).all()
    return [
        ProjectSubmissionResponse(
            id=sub.id,
            project_id=proj.id,
            project_slug=proj.slug,
            project_title=proj.title,
            project_type=proj.project_type,
            discipline_name=proj.discipline_name,
            artifact_url=sub.artifact_url,
            summary_text=sub.summary_text,
            status=sub.status,
            review_feedback=sub.review_feedback,
            score_percent=sub.score_percent,
            submitted_at=sub.submitted_at,
            reviewed_at=sub.reviewed_at,
        )
        for sub, proj in rows
    ]


@router.post("/submissions/{submission_id}/review", response_model=ProjectSubmissionResponse)
def review_project_submission(
    submission_id: UUID,
    payload: ProjectSubmissionReviewRequest,
    background_tasks: BackgroundTasks,
    reviewer: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> ProjectSubmissionResponse:
    sub = db.scalar(select(ProjectSubmission).where(ProjectSubmission.id == submission_id))
    if sub is None:
        raise HTTPException(status_code=404, detail="Project submission not found.")
    student = db.scalar(select(User).where(User.id == sub.user_id))
    assert_reviewer_tenant_access(reviewer, student)
    proj = db.scalar(select(LabProject).where(LabProject.id == sub.project_id))
    assert proj is not None

    sub.reviewer_id = reviewer.id
    sub.review_feedback = payload.feedback.strip()
    sub.score_percent = payload.score_percent
    sub.status = "verified" if payload.verified and payload.score_percent >= 70 else "reviewed"
    sub.reviewed_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            actor_user_id=reviewer.id,
            action="project_submission_reviewed",
            resource_type="project_submission",
            resource_id=str(sub.id),
            institution_id=student.institution_id if student else None,
            details_json={"score_percent": payload.score_percent, "status": sub.status},
        )
    )
    db.commit()
    db.refresh(sub)
    if student is not None:
        notify_project_status(
            db,
            student=student,
            submission_id=sub.id,
            project_title=proj.title,
            status=sub.status,
            score_percent=sub.score_percent,
            feedback=sub.review_feedback,
            background_tasks=background_tasks,
        )

    return ProjectSubmissionResponse(
        id=sub.id,
        project_id=proj.id,
        project_slug=proj.slug,
        project_title=proj.title,
        project_type=proj.project_type,
        discipline_name=proj.discipline_name,
        artifact_url=sub.artifact_url,
        summary_text=sub.summary_text,
        status=sub.status,
        review_feedback=sub.review_feedback,
        score_percent=sub.score_percent,
        submitted_at=sub.submitted_at,
        reviewed_at=sub.reviewed_at,
    )
