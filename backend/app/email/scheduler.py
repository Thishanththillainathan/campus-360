import asyncio
import logging
import os
import socket
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.email.notifications import run_periodic_admin_reports
from app.email.reminders import run_deadline_reminders
from app.email.service import process_pending_retries
from app.models.email_automation import SchedulerLease

logger = logging.getLogger("campus360.scheduler")

INSTANCE_ID = f"{socket.gethostname()}:{os.getpid()}"


def try_acquire_lease(
    db: Session,
    *,
    job_name: str,
    ttl_seconds: int = 300,
    instance_id: str = INSTANCE_ID,
    now: datetime | None = None,
) -> bool:
    """
    Acquire a PostgreSQL-backed distributed lease so multi-instance deployments
    do not execute scheduled reminder/report sweeps concurrently.
    """
    ref_now = now or datetime.now(timezone.utc)
    lock_until = ref_now + timedelta(seconds=ttl_seconds)

    existing = db.scalar(select(SchedulerLease).where(SchedulerLease.job_name == job_name))
    if existing is None:
        db.add(
            SchedulerLease(
                job_name=job_name,
                locked_until=lock_until,
                locked_by=instance_id,
                last_run_at=ref_now,
            )
        )
        try:
            db.commit()
            return True
        except IntegrityError:
            db.rollback()

    stmt = (
        update(SchedulerLease)
        .where(
            SchedulerLease.job_name == job_name,
            SchedulerLease.locked_until <= ref_now,
        )
        .values(
            locked_until=lock_until,
            locked_by=instance_id,
            last_run_at=ref_now,
        )
    )
    result = db.execute(stmt)
    db.commit()
    return (result.rowcount or 0) > 0


def run_scheduled_email_jobs_once(
    db: Session,
    *,
    now: datetime | None = None,
    bypass_lease: bool = False,
) -> dict[str, int]:
    """Execute one sweep of deadline reminders, periodic admin reports, and retries."""
    ref_now = now or datetime.now(timezone.utc)
    reminders_sent = 0
    reports_sent = 0

    if bypass_lease or try_acquire_lease(db, job_name="deadline_reminders", now=ref_now):
        reminders_sent = run_deadline_reminders(db, now=ref_now)

    if bypass_lease or try_acquire_lease(db, job_name="admin_reports", now=ref_now):
        reports_sent = run_periodic_admin_reports(db, now=ref_now)

    retries_delivered = process_pending_retries(db, now=ref_now)
    return {
        "reminders_sent": reminders_sent,
        "reports_sent": reports_sent,
        "retries_delivered": retries_delivered,
    }


async def email_scheduler_loop(stop_event: asyncio.Event) -> None:
    """Lightweight asyncio worker loop run inside FastAPI lifespan."""
    poll_seconds = max(10, settings.EMAIL_SCHEDULER_POLL_SECONDS)
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=poll_seconds)
            break
        except asyncio.TimeoutError:
            pass

        def _tick() -> None:
            db = SessionLocal()
            try:
                summary = run_scheduled_email_jobs_once(db)
                if any(summary.values()):
                    logger.info("Scheduled email sweep complete: %s", summary)
            except Exception as exc:
                logger.warning("Scheduled email sweep error: %s", type(exc).__name__)
            finally:
                db.close()

        await asyncio.to_thread(_tick)
