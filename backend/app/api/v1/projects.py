from collections import defaultdict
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
from app.models.student_projects import (
    EvidenceReview,
    ProjectEvidence,
    ProjectSkill,
    StudentProject,
)
from app.models.taxonomy import EducationDomain
from app.models.user import User
from app.schemas.lab_placement import (
    LabProjectResponse,
    ProjectSubmissionCreateRequest,
    ProjectSubmissionResponse,
    ProjectSubmissionReviewRequest,
)
from app.schemas.student_projects import (
    EvidenceReviewCreateRequest,
    EvidenceReviewItem,
    ProjectEvidenceCreateRequest,
    ProjectEvidenceResponse,
    ProjectSkillItem,
    ProjectSkillsAssignRequest,
    StudentProjectCreateRequest,
    StudentProjectResponse,
    StudentProjectUpdateRequest,
)
from app.services.achievement_service import record_learning_activity

router = APIRouter(prefix="/projects", tags=["projects"])

REVIEWER_ROLES = ("mentor", "faculty", "dept_admin", "institution_admin", "admin", "super_admin")


def _build_student_project_responses(
    db: Session, projects: list[StudentProject]
) -> list[StudentProjectResponse]:
    if not projects:
        return []
    proj_ids = [p.id for p in projects]

    ev_rows = db.scalars(
        select(ProjectEvidence)
        .where(ProjectEvidence.project_id.in_(proj_ids))
        .order_by(ProjectEvidence.created_at.desc())
    ).all()
    ev_ids = [e.id for e in ev_rows]

    reviews_by_ev: dict[UUID, list[EvidenceReviewItem]] = defaultdict(list)
    if ev_ids:
        rev_rows = db.execute(
            select(EvidenceReview, User.full_name)
            .outerjoin(User, User.id == EvidenceReview.reviewer_id)
            .where(EvidenceReview.evidence_id.in_(ev_ids))
            .order_by(EvidenceReview.reviewed_at.desc())
        ).all()
        for rev, rname in rev_rows:
            reviews_by_ev[rev.evidence_id].append(
                EvidenceReviewItem(
                    id=rev.id,
                    reviewer_id=rev.reviewer_id,
                    reviewer_name=rname,
                    status=rev.status,
                    remarks=rev.remarks,
                    reviewed_at=rev.reviewed_at,
                )
            )

    ev_by_proj: dict[UUID, list[ProjectEvidenceResponse]] = defaultdict(list)
    approved_projects: set[UUID] = set()
    for e in ev_rows:
        if e.status == "approved":
            approved_projects.add(e.project_id)
        ev_by_proj[e.project_id].append(
            ProjectEvidenceResponse(
                id=e.id,
                project_id=e.project_id,
                evidence_url=e.evidence_url,
                evidence_type=e.evidence_type,
                description=e.description,
                status=e.status,
                reviews=reviews_by_ev.get(e.id, []),
                created_at=e.created_at,
                updated_at=e.updated_at,
            )
        )

    ps_rows = db.execute(
        select(ProjectSkill, Skill)
        .join(Skill, Skill.id == ProjectSkill.skill_id)
        .where(ProjectSkill.project_id.in_(proj_ids))
        .order_by(Skill.name)
    ).all()
    skills_by_proj: dict[UUID, list[ProjectSkillItem]] = defaultdict(list)
    for ps, sk in ps_rows:
        # Adding a project or mapping skills never auto-verifies a skill; only approved evidence promotes it
        state = (
            "approved_project_evidence"
            if ps.project_id in approved_projects
            else "self_declared_pending"
        )
        skills_by_proj[ps.project_id].append(
            ProjectSkillItem(
                skill_id=sk.id,
                skill_slug=sk.slug,
                skill_name=sk.name,
                category=sk.category,
                proficiency_note=ps.proficiency_note,
                verification_state=state,
            )
        )

    return [
        StudentProjectResponse(
            id=p.id,
            user_id=p.user_id,
            title=p.title,
            description=p.description,
            category=p.category,
            technologies=p.technologies_json or [],
            start_date=p.start_date,
            completion_date=p.completion_date,
            github_url=p.github_url,
            demo_url=p.demo_url,
            skills=skills_by_proj.get(p.id, []),
            evidence=ev_by_proj.get(p.id, []),
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in projects
    ]


# --- Existing M17 Lab Catalog & Submissions (preserved backward compatibility) ---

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

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=40,
        reason=f"Submitted lab project: {project.title}",
        reference_type="project_submission",
        reference_id=str(sub.id),
        idempotency_key=f"lab_sub:{sub.id}",
    )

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

    if sub.status == "verified" and student is not None:
        record_learning_activity(
            db,
            user_id=student.id,
            points=60,
            reason=f"Verified lab project: {proj.title}",
            reference_type="project_verified",
            reference_id=str(sub.id),
            idempotency_key=f"lab_ver:{sub.id}",
        )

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


# --- Module 03: Student Project-to-Skill Mapper & Evidence Verification ---

@router.get("/my", response_model=list[StudentProjectResponse])
def list_my_student_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StudentProjectResponse]:
    projects = db.scalars(
        select(StudentProject)
        .where(StudentProject.user_id == current_user.id)
        .order_by(StudentProject.created_at.desc())
    ).all()
    return _build_student_project_responses(db, list(projects))


@router.post("", response_model=StudentProjectResponse, status_code=status.HTTP_201_CREATED)
def create_student_project(
    payload: StudentProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProjectResponse:
    proj = StudentProject(
        user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        technologies_json=[t.strip() for t in payload.technologies if t.strip()],
        start_date=payload.start_date,
        completion_date=payload.completion_date,
        github_url=str(payload.github_url) if payload.github_url else None,
        demo_url=str(payload.demo_url) if payload.demo_url else None,
    )
    db.add(proj)
    db.flush()

    if payload.skill_slugs:
        clean_slugs = list(dict.fromkeys(s.strip().lower() for s in payload.skill_slugs if s.strip()))
        skills = db.scalars(select(Skill).where(Skill.slug.in_(clean_slugs))).all()
        by_slug = {s.slug: s for s in skills}
        missing = [s for s in clean_slugs if s not in by_slug]
        if missing:
            db.rollback()
            raise HTTPException(
                status_code=404, detail=f"Unknown skill slug(s): {', '.join(missing)}"
            )
        for slug in clean_slugs:
            db.add(ProjectSkill(project_id=proj.id, skill_id=by_slug[slug].id))

    db.commit()
    db.refresh(proj)

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=40,
        reason=f"Added project: {proj.title}",
        reference_type="student_project",
        reference_id=str(proj.id),
        idempotency_key=f"stu_proj:{proj.id}",
    )

    return _build_student_project_responses(db, [proj])[0]


@router.post("/evidence/{evidence_id}/review", response_model=ProjectEvidenceResponse)
def review_student_project_evidence(
    evidence_id: UUID,
    payload: EvidenceReviewCreateRequest,
    reviewer: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> ProjectEvidenceResponse:
    ev = db.scalar(select(ProjectEvidence).where(ProjectEvidence.id == evidence_id))
    if ev is None:
        raise HTTPException(status_code=404, detail="Project evidence not found.")
    proj = db.scalar(select(StudentProject).where(StudentProject.id == ev.project_id))
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    student = db.scalar(select(User).where(User.id == proj.user_id))
    assert_reviewer_tenant_access(reviewer, student)

    ev.status = payload.status
    review = EvidenceReview(
        evidence_id=ev.id,
        reviewer_id=reviewer.id,
        status=payload.status,
        remarks=payload.remarks.strip(),
    )
    db.add(review)
    db.add(
        AuditLog(
            actor_user_id=reviewer.id,
            action=f"project_evidence_{payload.status}",
            resource_type="project_evidence",
            resource_id=str(ev.id),
            institution_id=student.institution_id if student else None,
            details_json={"project_id": str(proj.id), "status": payload.status},
        )
    )

    # Only when evidence is APPROVED do we promote it to verified SkillEvidence for mapped skills
    if payload.status == "approved" and student is not None:
        mapped_skills = db.scalars(
            select(Skill)
            .join(ProjectSkill, ProjectSkill.skill_id == Skill.id)
            .where(ProjectSkill.project_id == proj.id)
        ).all()
        for sk in mapped_skills:
            existing_se = db.scalar(
                select(SkillEvidence).where(
                    SkillEvidence.user_id == student.id,
                    SkillEvidence.skill_id == sk.id,
                    SkillEvidence.evidence_type == "project_url",
                    SkillEvidence.url == ev.evidence_url,
                )
            )
            if existing_se is None:
                db.add(
                    SkillEvidence(
                        user_id=student.id,
                        skill_id=sk.id,
                        evidence_type="project_url",
                        title=f"Approved project: {proj.title}",
                        url=ev.evidence_url,
                        notes=payload.remarks.strip(),
                        is_demo=False,
                    )
                )

    db.commit()
    db.refresh(ev)

    if payload.status == "approved" and student is not None:
        record_learning_activity(
            db,
            user_id=student.id,
            points=60,
            reason=f"Approved project evidence for {proj.title}",
            reference_type="project_evidence",
            reference_id=str(ev.id),
            idempotency_key=f"proj_ev_app:{ev.id}",
        )

    rev_rows = db.execute(
        select(EvidenceReview, User.full_name)
        .outerjoin(User, User.id == EvidenceReview.reviewer_id)
        .where(EvidenceReview.evidence_id == ev.id)
        .order_by(EvidenceReview.reviewed_at.desc())
    ).all()
    return ProjectEvidenceResponse(
        id=ev.id,
        project_id=ev.project_id,
        evidence_url=ev.evidence_url,
        evidence_type=ev.evidence_type,
        description=ev.description,
        status=ev.status,
        reviews=[
            EvidenceReviewItem(
                id=r.id,
                reviewer_id=r.reviewer_id,
                reviewer_name=rname,
                status=r.status,
                remarks=r.remarks,
                reviewed_at=r.reviewed_at,
            )
            for r, rname in rev_rows
        ],
        created_at=ev.created_at,
        updated_at=ev.updated_at,
    )


@router.get("/{project_id}", response_model=StudentProjectResponse)
def get_student_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProjectResponse:
    proj = db.scalar(select(StudentProject).where(StudentProject.id == project_id))
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if proj.user_id != current_user.id and current_user.role not in REVIEWER_ROLES:
        raise HTTPException(status_code=403, detail="Not authorized to view this project.")
    return _build_student_project_responses(db, [proj])[0]


@router.patch("/{project_id}", response_model=StudentProjectResponse)
def update_student_project(
    project_id: UUID,
    payload: StudentProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProjectResponse:
    proj = db.scalar(
        select(StudentProject).where(
            StudentProject.id == project_id,
            StudentProject.user_id == current_user.id,
        )
    )
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    if payload.title is not None:
        proj.title = payload.title.strip()
    if payload.description is not None:
        proj.description = payload.description.strip()
    if payload.category is not None:
        proj.category = payload.category.strip()
    if payload.technologies is not None:
        proj.technologies_json = [t.strip() for t in payload.technologies if t.strip()]
    if "start_date" in payload.model_fields_set:
        proj.start_date = payload.start_date
    if "completion_date" in payload.model_fields_set:
        proj.completion_date = payload.completion_date
    if "github_url" in payload.model_fields_set:
        proj.github_url = str(payload.github_url) if payload.github_url else None
    if "demo_url" in payload.model_fields_set:
        proj.demo_url = str(payload.demo_url) if payload.demo_url else None

    db.commit()
    db.refresh(proj)
    return _build_student_project_responses(db, [proj])[0]


@router.delete("/{project_id}")
def delete_student_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    proj = db.scalar(
        select(StudentProject).where(
            StudentProject.id == project_id,
            StudentProject.user_id == current_user.id,
        )
    )
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    db.delete(proj)
    db.commit()
    return {"message": "Project deleted"}


@router.post("/{project_id}/skills", response_model=StudentProjectResponse)
def map_skills_to_project(
    project_id: UUID,
    payload: ProjectSkillsAssignRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProjectResponse:
    proj = db.scalar(
        select(StudentProject).where(
            StudentProject.id == project_id,
            StudentProject.user_id == current_user.id,
        )
    )
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    clean_slugs = list(dict.fromkeys(s.strip().lower() for s in payload.skill_slugs if s.strip()))
    skills = db.scalars(select(Skill).where(Skill.slug.in_(clean_slugs))).all()
    by_slug = {s.slug: s for s in skills}
    missing = [s for s in clean_slugs if s not in by_slug]
    if missing:
        raise HTTPException(status_code=404, detail=f"Unknown skill slug(s): {', '.join(missing)}")

    existing_ids = set(
        db.scalars(select(ProjectSkill.skill_id).where(ProjectSkill.project_id == proj.id)).all()
    )
    for slug in clean_slugs:
        sk = by_slug[slug]
        if sk.id not in existing_ids:
            db.add(
                ProjectSkill(
                    project_id=proj.id,
                    skill_id=sk.id,
                    proficiency_note=payload.proficiency_note.strip()
                    if payload.proficiency_note
                    else None,
                )
            )
    db.commit()
    return _build_student_project_responses(db, [proj])[0]


@router.post(
    "/{project_id}/evidence",
    response_model=ProjectEvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_student_project_evidence(
    project_id: UUID,
    payload: ProjectEvidenceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectEvidenceResponse:
    proj = db.scalar(
        select(StudentProject).where(
            StudentProject.id == project_id,
            StudentProject.user_id == current_user.id,
        )
    )
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    ev = ProjectEvidence(
        project_id=proj.id,
        evidence_url=str(payload.evidence_url),
        evidence_type=payload.evidence_type,
        description=payload.description.strip() if payload.description else None,
        status="pending",
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ProjectEvidenceResponse(
        id=ev.id,
        project_id=ev.project_id,
        evidence_url=ev.evidence_url,
        evidence_type=ev.evidence_type,
        description=ev.description,
        status=ev.status,
        reviews=[],
        created_at=ev.created_at,
        updated_at=ev.updated_at,
    )


@router.get("/{project_id}/evidence", response_model=list[ProjectEvidenceResponse])
def list_student_project_evidence(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectEvidenceResponse]:
    proj = db.scalar(select(StudentProject).where(StudentProject.id == project_id))
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if proj.user_id != current_user.id and current_user.role not in REVIEWER_ROLES:
        raise HTTPException(status_code=403, detail="Not authorized to view this project's evidence.")
    return _build_student_project_responses(db, [proj])[0].evidence
