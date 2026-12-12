from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from uuid import UUID

from fastapi import BackgroundTasks
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.email.service import create_action_token, enqueue_email
from app.email.templates import (
    render_admin_notification_email,
    render_admin_report_email,
    render_assessment_status_email,
    render_assessment_submitted_email,
    render_password_reset_email,
    render_project_status_email,
    render_project_submitted_email,
    render_verification_email,
)
from app.models.advanced_learning import AssessmentSubmission
from app.models.governance import Institution
from app.models.lab_and_placement import ProjectSubmission
from app.models.user import User

INSTITUTION_ADMIN_ROLES = ("institution_admin", "dept_admin")
PLATFORM_ADMIN_ROLES = ("super_admin", "admin")


# --- Module 1: Verification & Password Reset ---

def send_verification_email_for_user(
    db: Session,
    user: User,
    background_tasks: BackgroundTasks | None = None,
) -> bool:
    if user.email_verified or not user.is_active:
        return False
    raw_token, token_row = create_action_token(
        db,
        user=user,
        purpose="email_verification",
        expires_minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES,
        invalidate_existing=True,
    )
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={quote(raw_token, safe='')}"
    rendered = render_verification_email(
        full_name=user.full_name,
        verify_url=verify_url,
        expires_minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES,
    )
    row = enqueue_email(
        db,
        event_type="email_verification",
        recipient_email=user.email,
        recipient_user_id=user.id,
        institution_id=user.institution_id,
        rendered=rendered,
        idempotency_key=f"verify:{user.id}:{token_row.id}",
        background_tasks=background_tasks,
    )
    return row is not None


def send_password_reset_email_for_user(
    db: Session,
    user: User,
    background_tasks: BackgroundTasks | None = None,
) -> bool:
    if not user.is_active:
        return False
    raw_token, token_row = create_action_token(
        db,
        user=user,
        purpose="password_reset",
        expires_minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES,
        invalidate_existing=True,
    )
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={quote(raw_token, safe='')}"
    rendered = render_password_reset_email(
        full_name=user.full_name,
        reset_url=reset_url,
        expires_minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES,
    )
    row = enqueue_email(
        db,
        event_type="password_reset",
        recipient_email=user.email,
        recipient_user_id=user.id,
        institution_id=user.institution_id,
        rendered=rendered,
        idempotency_key=f"pwd_reset:{user.id}:{token_row.id}",
        background_tasks=background_tasks,
    )
    return row is not None


# --- Module 2: Assessment & Project Status Emails ---

def notify_assessment_submitted(
    db: Session,
    *,
    student: User,
    submission_id: UUID,
    template_title: str,
    assessment_type: str,
    skill_name: str,
    background_tasks: BackgroundTasks | None = None,
) -> None:
    rendered = render_assessment_submitted_email(
        full_name=student.full_name,
        title=template_title,
        assessment_type=assessment_type,
        skill_name=skill_name,
    )
    enqueue_email(
        db,
        event_type="assessment_submitted",
        recipient_email=student.email,
        recipient_user_id=student.id,
        institution_id=student.institution_id,
        rendered=rendered,
        idempotency_key=f"assessment_submitted:{submission_id}",
        background_tasks=background_tasks,
    )
    notify_admins_of_event(
        db,
        institution_id=student.institution_id,
        event_key=f"admin_assess_sub:{submission_id}",
        event_title="New assessment submission awaiting review",
        detail_rows=[
            ("Submission ID", str(submission_id)),
            ("Assessment", template_title),
            ("Skill", skill_name),
            ("Format", assessment_type),
        ],
        app_path="/assess",
        background_tasks=background_tasks,
    )


def notify_assessment_status(
    db: Session,
    *,
    student: User,
    submission_id: UUID,
    template_title: str,
    status: str,
    score_percent: float,
    feedback: str | None,
    background_tasks: BackgroundTasks | None = None,
) -> None:
    rendered = render_assessment_status_email(
        full_name=student.full_name,
        title=template_title,
        status=status,
        score_percent=score_percent,
        feedback=feedback,
    )
    score_key = int(round(score_percent * 10))
    enqueue_email(
        db,
        event_type="assessment_status",
        recipient_email=student.email,
        recipient_user_id=student.id,
        institution_id=student.institution_id,
        rendered=rendered,
        idempotency_key=f"assessment_status:{submission_id}:{status}:{score_key}",
        background_tasks=background_tasks,
    )


def notify_project_submitted(
    db: Session,
    *,
    student: User,
    submission_id: UUID,
    project_title: str,
    discipline_name: str,
    background_tasks: BackgroundTasks | None = None,
) -> None:
    rendered = render_project_submitted_email(
        full_name=student.full_name,
        project_title=project_title,
        discipline=discipline_name,
    )
    enqueue_email(
        db,
        event_type="project_submitted",
        recipient_email=student.email,
        recipient_user_id=student.id,
        institution_id=student.institution_id,
        rendered=rendered,
        idempotency_key=f"project_submitted:{submission_id}",
        background_tasks=background_tasks,
    )
    notify_admins_of_event(
        db,
        institution_id=student.institution_id,
        event_key=f"admin_proj_sub:{submission_id}",
        event_title="New lab project submission awaiting review",
        detail_rows=[
            ("Submission ID", str(submission_id)),
            ("Project", project_title),
            ("Discipline", discipline_name),
        ],
        app_path="/projects",
        background_tasks=background_tasks,
    )


def notify_project_status(
    db: Session,
    *,
    student: User,
    submission_id: UUID,
    project_title: str,
    status: str,
    score_percent: float | None,
    feedback: str | None,
    background_tasks: BackgroundTasks | None = None,
) -> None:
    rendered = render_project_status_email(
        full_name=student.full_name,
        project_title=project_title,
        status=status,
        score_percent=score_percent,
        feedback=feedback,
    )
    score_key = int(round((score_percent or 0.0) * 10))
    enqueue_email(
        db,
        event_type="project_status",
        recipient_email=student.email,
        recipient_user_id=student.id,
        institution_id=student.institution_id,
        rendered=rendered,
        idempotency_key=f"project_status:{submission_id}:{status}:{score_key}",
        background_tasks=background_tasks,
    )


# --- Module 4: Admin Notifications & Periodic Reports ---

def get_authorized_admins(db: Session, institution_id: UUID | None) -> list[User]:
    """
    Return only active, verified/authorized administrators scoped strictly to `institution_id`
    (or platform super_admin/admin users when `institution_id` is None).
    """
    if institution_id is not None:
        return list(
            db.scalars(
                select(User).where(
                    User.is_active.is_(True),
                    User.institution_id == institution_id,
                    User.role.in_(INSTITUTION_ADMIN_ROLES),
                )
            ).all()
        )
    return list(
        db.scalars(
            select(User).where(
                User.is_active.is_(True),
                User.institution_id.is_(None),
                User.role.in_(PLATFORM_ADMIN_ROLES),
            )
        ).all()
    )


def notify_admins_of_event(
    db: Session,
    *,
    institution_id: UUID | None,
    event_key: str,
    event_title: str,
    detail_rows: list[tuple[str, str]],
    app_path: str = "/governance",
    background_tasks: BackgroundTasks | None = None,
) -> int:
    admins = get_authorized_admins(db, institution_id)
    if not admins:
        return 0

    scope_label = f"Institution {str(institution_id)[:8]}" if institution_id else "Platform Admin"
    if institution_id is not None:
        inst = db.scalar(select(Institution).where(Institution.id == institution_id))
        if inst is not None:
            scope_label = inst.name

    sent = 0
    for admin in admins:
        rendered = render_admin_notification_email(
            admin_name=admin.full_name,
            scope_label=scope_label,
            event_title=event_title,
            detail_rows=detail_rows,
            app_path=app_path,
        )
        row = enqueue_email(
            db,
            event_type="admin_notification",
            recipient_email=admin.email,
            recipient_user_id=admin.id,
            institution_id=institution_id,
            rendered=rendered,
            idempotency_key=f"{event_key}:{admin.id}",
            background_tasks=background_tasks,
        )
        if row is not None:
            sent += 1
    return sent


def _compute_aggregated_metrics(
    db: Session,
    *,
    institution_id: UUID | None,
    window_start: datetime,
    window_end: datetime,
) -> list[tuple[str, str]]:
    if institution_id is not None:
        user_ids = list(
            db.scalars(select(User.id).where(User.institution_id == institution_id)).all()
        )
        reg_count = (
            db.scalar(
                select(func.count(User.id)).where(
                    User.institution_id == institution_id,
                    User.created_at >= window_start,
                    User.created_at <= window_end,
                )
            )
            or 0
        )
        if not user_ids:
            return [
                ("New Registrations", str(int(reg_count))),
                ("Assessment Submissions", "0"),
                ("Project Submissions", "0"),
                ("Verified / Completed Activities", "0"),
                ("Pending Review Count", "0"),
            ]
        assess_new = (
            db.scalar(
                select(func.count(AssessmentSubmission.id)).where(
                    AssessmentSubmission.user_id.in_(user_ids),
                    AssessmentSubmission.created_at >= window_start,
                    AssessmentSubmission.created_at <= window_end,
                )
            )
            or 0
        )
        proj_new = (
            db.scalar(
                select(func.count(ProjectSubmission.id)).where(
                    ProjectSubmission.user_id.in_(user_ids),
                    ProjectSubmission.submitted_at >= window_start,
                    ProjectSubmission.submitted_at <= window_end,
                )
            )
            or 0
        )
        assess_verified = (
            db.scalar(
                select(func.count(AssessmentSubmission.id)).where(
                    AssessmentSubmission.user_id.in_(user_ids),
                    AssessmentSubmission.status == "verified",
                    AssessmentSubmission.reviewed_at >= window_start,
                    AssessmentSubmission.reviewed_at <= window_end,
                )
            )
            or 0
        )
        proj_verified = (
            db.scalar(
                select(func.count(ProjectSubmission.id)).where(
                    ProjectSubmission.user_id.in_(user_ids),
                    ProjectSubmission.status == "verified",
                    ProjectSubmission.reviewed_at >= window_start,
                    ProjectSubmission.reviewed_at <= window_end,
                )
            )
            or 0
        )
        assess_pending = (
            db.scalar(
                select(func.count(AssessmentSubmission.id)).where(
                    AssessmentSubmission.user_id.in_(user_ids),
                    AssessmentSubmission.status == "submitted",
                )
            )
            or 0
        )
        proj_pending = (
            db.scalar(
                select(func.count(ProjectSubmission.id)).where(
                    ProjectSubmission.user_id.in_(user_ids),
                    ProjectSubmission.status == "submitted",
                )
            )
            or 0
        )
    else:
        reg_count = (
            db.scalar(
                select(func.count(User.id)).where(
                    User.created_at >= window_start,
                    User.created_at <= window_end,
                )
            )
            or 0
        )
        assess_new = (
            db.scalar(
                select(func.count(AssessmentSubmission.id)).where(
                    AssessmentSubmission.created_at >= window_start,
                    AssessmentSubmission.created_at <= window_end,
                )
            )
            or 0
        )
        proj_new = (
            db.scalar(
                select(func.count(ProjectSubmission.id)).where(
                    ProjectSubmission.submitted_at >= window_start,
                    ProjectSubmission.submitted_at <= window_end,
                )
            )
            or 0
        )
        assess_verified = (
            db.scalar(
                select(func.count(AssessmentSubmission.id)).where(
                    AssessmentSubmission.status == "verified",
                    AssessmentSubmission.reviewed_at >= window_start,
                    AssessmentSubmission.reviewed_at <= window_end,
                )
            )
            or 0
        )
        proj_verified = (
            db.scalar(
                select(func.count(ProjectSubmission.id)).where(
                    ProjectSubmission.status == "verified",
                    ProjectSubmission.reviewed_at >= window_start,
                    ProjectSubmission.reviewed_at <= window_end,
                )
            )
            or 0
        )
        assess_pending = (
            db.scalar(
                select(func.count(AssessmentSubmission.id)).where(
                    AssessmentSubmission.status == "submitted",
                )
            )
            or 0
        )
        proj_pending = (
            db.scalar(
                select(func.count(ProjectSubmission.id)).where(
                    ProjectSubmission.status == "submitted",
                )
            )
            or 0
        )

    return [
        ("New Registrations", str(int(reg_count))),
        ("Assessment Submissions", str(int(assess_new))),
        ("Project Submissions", str(int(proj_new))),
        ("Verified Activities", str(int(assess_verified) + int(proj_verified))),
        ("Pending Review Count", str(int(assess_pending) + int(proj_pending))),
    ]


def run_periodic_admin_reports(db: Session, now: datetime | None = None) -> int:
    """
    Generate and deliver aggregated periodic activity reports strictly to authorized
    institution and platform administrators with duplicate suppression per period.
    """
    ref_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    interval_hours = max(1, settings.ADMIN_REPORT_INTERVAL_HOURS)
    window_start = ref_now - timedelta(hours=interval_hours)
    bucket = int(ref_now.timestamp() // (interval_hours * 3600))
    period_label = f"Last {interval_hours}h ending {ref_now.strftime('%Y-%m-%d %H:%M UTC')}"

    total_sent = 0

    # 1. Institution-scoped reports (strict tenant isolation)
    institutions = db.scalars(select(Institution).where(Institution.is_active.is_(True))).all()
    for inst in institutions:
        admins = get_authorized_admins(db, inst.id)
        if not admins:
            continue
        metrics = _compute_aggregated_metrics(
            db,
            institution_id=inst.id,
            window_start=window_start,
            window_end=ref_now,
        )
        for admin in admins:
            rendered = render_admin_report_email(
                admin_name=admin.full_name,
                scope_label=inst.name,
                period_label=period_label,
                metrics=metrics,
            )
            row = enqueue_email(
                db,
                event_type="admin_report",
                recipient_email=admin.email,
                recipient_user_id=admin.id,
                institution_id=inst.id,
                rendered=rendered,
                idempotency_key=f"admin_report:inst:{inst.id}:{bucket}:{admin.id}",
                deliver_immediately=True,
            )
            if row is not None:
                total_sent += 1

    # 2. Platform-level super_admin/admin aggregated reports
    platform_admins = get_authorized_admins(db, None)
    if platform_admins:
        platform_metrics = _compute_aggregated_metrics(
            db,
            institution_id=None,
            window_start=window_start,
            window_end=ref_now,
        )
        for admin in platform_admins:
            rendered = render_admin_report_email(
                admin_name=admin.full_name,
                scope_label="CAMPUS 360 Platform",
                period_label=period_label,
                metrics=platform_metrics,
            )
            row = enqueue_email(
                db,
                event_type="admin_report",
                recipient_email=admin.email,
                recipient_user_id=admin.id,
                institution_id=None,
                rendered=rendered,
                idempotency_key=f"admin_report:platform:{bucket}:{admin.id}",
                deliver_immediately=True,
            )
            if row is not None:
                total_sent += 1

    return total_sent
