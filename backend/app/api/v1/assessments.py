from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import assert_reviewer_tenant_access, get_current_user, require_roles
from app.db.session import get_db
from app.email.notifications import notify_assessment_status, notify_assessment_submitted
from app.models.advanced_learning import AssessmentSubmission, AssessmentTemplate
from app.models.assessment import SkillEvidence
from app.models.career import Skill
from app.models.ecosystem import AuditLog
from app.models.user import User
from app.schemas.advanced_learning import (
    AssessmentSubmissionResponse,
    AssessmentSubmitRequest,
    AssessmentTemplateResponse,
    AssessmentVerifyRequest,
)
from app.schemas.quiz import RecalculationDiffResponse
from app.services.achievement_service import record_learning_activity
from app.services.analysis_service import (
    record_recalculation_snapshot,
    run_gap_analysis_for_user,
)

router = APIRouter(prefix="/assessments", tags=["assessments"])

REVIEWER_ROLES = ("mentor", "faculty", "dept_admin", "institution_admin", "admin", "super_admin")


@router.get("/templates", response_model=list[AssessmentTemplateResponse])
def list_assessment_templates(
    skill_slug: str | None = Query(default=None),
    assessment_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AssessmentTemplateResponse]:
    stmt = (
        select(AssessmentTemplate, Skill)
        .join(Skill, Skill.id == AssessmentTemplate.skill_id)
        .where(AssessmentTemplate.is_active.is_(True))
        .order_by(Skill.name, AssessmentTemplate.title)
    )
    if skill_slug:
        stmt = stmt.where(Skill.slug == skill_slug)
    if assessment_type:
        stmt = stmt.where(AssessmentTemplate.assessment_type == assessment_type)

    rows = db.execute(stmt).all()
    return [
        AssessmentTemplateResponse(
            id=t.id,
            skill_slug=s.slug,
            skill_name=s.name,
            assessment_type=t.assessment_type,
            title=t.title,
            instructions=t.instructions,
            rubric=t.rubric_json or [],
            max_score=t.max_score,
            passing_score=t.passing_score,
            version=t.version,
            accommodations=t.accommodations_json or {},
        )
        for t, s in rows
    ]


@router.post("/submit", response_model=AssessmentSubmissionResponse, status_code=status.HTTP_201_CREATED)
def submit_advanced_assessment(
    payload: AssessmentSubmitRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentSubmissionResponse:
    tmpl = db.scalar(
        select(AssessmentTemplate).where(
            AssessmentTemplate.id == payload.template_id,
            AssessmentTemplate.is_active.is_(True),
        )
    )
    if tmpl is None:
        raise HTTPException(status_code=404, detail="Assessment template not found.")

    if not payload.response_text and not payload.attachment_url:
        raise HTTPException(
            status_code=422,
            detail="Provide either a written response or an https/http evidence attachment URL.",
        )

    skill = db.scalar(select(Skill).where(Skill.id == tmpl.skill_id))
    assert skill is not None

    # Compute conservative self-rubric score from rubric criteria
    rubric = tmpl.rubric_json or []
    total_possible = sum(int(item.get("max_points", 0)) for item in rubric) or tmpl.max_score
    earned = 0
    for item in rubric:
        crit = str(item.get("criterion", ""))
        max_pts = int(item.get("max_points", 0))
        val = max(0, min(max_pts, int(payload.self_check_scores.get(crit, 0))))
        earned += val
    score_percent = round((earned / total_possible) * 100.0, 2) if total_possible > 0 else 0.0

    # Important: self-rubric submissions are NOT labeled verified professional capability
    before = None
    if current_user.profile and current_user.profile.target_career_slug:
        _, before, _ = run_gap_analysis_for_user(db, current_user)

    sub = AssessmentSubmission(
        user_id=current_user.id,
        template_id=tmpl.id,
        skill_id=skill.id,
        response_text=payload.response_text.strip() if payload.response_text else None,
        attachment_url=str(payload.attachment_url) if payload.attachment_url else None,
        self_check_json=payload.self_check_scores,
        score_percent=score_percent,
        passed=False,  # Pending instructor verification or automated grading
        assessment_source="self_rubric",
        accommodations_applied_json=payload.accommodations_applied,
        status="submitted",
    )
    db.add(sub)

    # Record task-level evidence (0.6 confidence ceiling), never elevated to verified quiz tier
    db.add(
        SkillEvidence(
            user_id=current_user.id,
            skill_id=skill.id,
            evidence_type="task_completed",
            title=f"Submitted {tmpl.assessment_type}: {tmpl.title} (self-rubric)",
            url=str(payload.attachment_url) if payload.attachment_url else None,
            is_demo=False,
        )
    )
    db.commit()
    db.refresh(sub)

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=20,
        reason=f"Submitted {tmpl.assessment_type} assessment for {skill.name}",
        reference_type="assessment_submission",
        reference_id=str(sub.id),
        idempotency_key=f"assess_sub:{sub.id}",
    )

    notify_assessment_submitted(
        db,
        student=current_user,
        submission_id=sub.id,
        template_title=tmpl.title,
        assessment_type=tmpl.assessment_type,
        skill_name=skill.name,
        background_tasks=background_tasks,
    )

    diff_resp = None
    if before is not None:
        _, diff = record_recalculation_snapshot(
            db,
            current_user,
            before,
            event_type="advanced_assessment_submitted",
            event_summary=f"Submitted {tmpl.assessment_type} assessment for {skill.name}",
        )
        if diff is not None:
            diff_resp = RecalculationDiffResponse(**diff.__dict__)

    return AssessmentSubmissionResponse(
        id=sub.id,
        template_id=tmpl.id,
        template_title=tmpl.title,
        assessment_type=tmpl.assessment_type,
        skill_slug=skill.slug,
        skill_name=skill.name,
        response_text=sub.response_text,
        attachment_url=sub.attachment_url,
        score_percent=sub.score_percent,
        passed=sub.passed,
        assessment_source=sub.assessment_source,
        status=sub.status,
        reviewer_feedback=sub.reviewer_feedback,
        accommodations_applied=sub.accommodations_applied_json or [],
        created_at=sub.created_at,
        reviewed_at=sub.reviewed_at,
        diff=diff_resp,
    )


@router.get("/submissions", response_model=list[AssessmentSubmissionResponse])
def list_my_submissions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AssessmentSubmissionResponse]:
    rows = db.execute(
        select(AssessmentSubmission, AssessmentTemplate, Skill)
        .join(AssessmentTemplate, AssessmentTemplate.id == AssessmentSubmission.template_id)
        .join(Skill, Skill.id == AssessmentSubmission.skill_id)
        .where(AssessmentSubmission.user_id == current_user.id)
        .order_by(AssessmentSubmission.created_at.desc())
    ).all()

    return [
        AssessmentSubmissionResponse(
            id=sub.id,
            template_id=tmpl.id,
            template_title=tmpl.title,
            assessment_type=tmpl.assessment_type,
            skill_slug=skill.slug,
            skill_name=skill.name,
            response_text=sub.response_text,
            attachment_url=sub.attachment_url,
            score_percent=sub.score_percent,
            passed=sub.passed,
            assessment_source=sub.assessment_source,
            status=sub.status,
            reviewer_feedback=sub.reviewer_feedback,
            accommodations_applied=sub.accommodations_applied_json or [],
            created_at=sub.created_at,
            reviewed_at=sub.reviewed_at,
        )
        for sub, tmpl, skill in rows
    ]


@router.post("/submissions/{submission_id}/verify", response_model=AssessmentSubmissionResponse)
def verify_submission_by_instructor(
    submission_id: UUID,
    payload: AssessmentVerifyRequest,
    background_tasks: BackgroundTasks,
    reviewer: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> AssessmentSubmissionResponse:
    sub = db.scalar(select(AssessmentSubmission).where(AssessmentSubmission.id == submission_id))
    if sub is None:
        raise HTTPException(status_code=404, detail="Assessment submission not found.")

    student = db.scalar(select(User).where(User.id == sub.user_id))
    assert_reviewer_tenant_access(reviewer, student)

    tmpl = db.scalar(select(AssessmentTemplate).where(AssessmentTemplate.id == sub.template_id))
    skill = db.scalar(select(Skill).where(Skill.id == sub.skill_id))
    assert tmpl is not None and skill is not None

    passed = payload.score_percent >= tmpl.passing_score
    sub.score_percent = payload.score_percent
    sub.passed = passed
    sub.assessment_source = "instructor_verified"
    sub.reviewer_user_id = reviewer.id
    sub.reviewer_feedback = payload.feedback.strip()
    sub.status = "verified" if passed else "reviewed"
    sub.reviewed_at = datetime.now(timezone.utc)

    if passed:
        db.add(
            SkillEvidence(
                user_id=sub.user_id,
                skill_id=skill.id,
                evidence_type="quiz_passed",
                title=f"Instructor verified {tmpl.title} ({payload.score_percent:.0f}%)",
                url=sub.attachment_url,
                is_demo=False,
            )
        )

    db.add(
        AuditLog(
            actor_user_id=reviewer.id,
            action="assessment_submission_verified",
            resource_type="assessment_submission",
            resource_id=str(sub.id),
            institution_id=student.institution_id if student else None,
            details_json={"score_percent": payload.score_percent, "passed": passed},
        )
    )
    db.commit()
    db.refresh(sub)

    if passed and student is not None:
        record_learning_activity(
            db,
            user_id=student.id,
            points=40,
            reason=f"Verified {tmpl.assessment_type} assessment for {skill.name}",
            reference_type="assessment_verified",
            reference_id=str(sub.id),
            idempotency_key=f"assess_ver:{sub.id}",
        )
    if student is not None:
        notify_assessment_status(
            db,
            student=student,
            submission_id=sub.id,
            template_title=tmpl.title,
            status=sub.status,
            score_percent=sub.score_percent,
            feedback=sub.reviewer_feedback,
            background_tasks=background_tasks,
        )
    return AssessmentSubmissionResponse(
        id=sub.id,
        template_id=tmpl.id,
        template_title=tmpl.title,
        assessment_type=tmpl.assessment_type,
        skill_slug=skill.slug,
        skill_name=skill.name,
        response_text=sub.response_text,
        attachment_url=sub.attachment_url,
        score_percent=sub.score_percent,
        passed=sub.passed,
        assessment_source=sub.assessment_source,
        status=sub.status,
        reviewer_feedback=sub.reviewer_feedback,
        accommodations_applied=sub.accommodations_applied_json or [],
        created_at=sub.created_at,
        reviewed_at=sub.reviewed_at,
    )
