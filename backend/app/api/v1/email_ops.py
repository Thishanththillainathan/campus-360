from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_roles
from app.db.session import get_db
from app.email.notifications import run_periodic_admin_reports
from app.email.reminders import run_deadline_reminders
from app.email.service import process_pending_retries
from app.models.email_automation import EmailOutbox
from app.models.user import User

router = APIRouter(prefix="/email", tags=["email"])


@router.post("/admin/run-reminders")
def trigger_deadline_reminders(
    _admin: User = Depends(require_roles("super_admin", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    sent = run_deadline_reminders(db)
    return {"reminders_sent": sent}


@router.post("/admin/run-reports")
def trigger_admin_reports(
    _admin: User = Depends(require_roles("super_admin", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    sent = run_periodic_admin_reports(db)
    return {"reports_sent": sent}


@router.post("/admin/process-retries")
def trigger_retry_sweep(
    _admin: User = Depends(require_roles("super_admin", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    delivered = process_pending_retries(db)
    return {"retries_delivered": delivered}


@router.get("/admin/outbox-summary")
def get_outbox_summary(
    actor: User = Depends(require_roles("super_admin", "admin", "institution_admin")),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(EmailOutbox.status, func.count(EmailOutbox.id)).group_by(EmailOutbox.status)
    if actor.role != "super_admin":
        stmt = stmt.where(EmailOutbox.institution_id == actor.institution_id)
    rows = db.execute(stmt).all()
    counts = {status_val: int(cnt) for status_val, cnt in rows}
    return {
        "effective_mode": settings.effective_email_mode,
        "scheduler_enabled": settings.EMAIL_SCHEDULER_ENABLED,
        "reminder_intervals_days": settings.deadline_reminder_intervals,
        "status_counts": counts,
    }
