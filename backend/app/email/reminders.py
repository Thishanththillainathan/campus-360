from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.email.service import enqueue_email
from app.email.templates import render_deadline_reminder_email
from app.models.advanced_learning import RevisionReview
from app.models.career import Skill
from app.models.opportunities import Opportunity, OpportunityBookmark
from app.models.roadmap import StudentTask
from app.models.user import User

COMPLETED_OR_CANCELLED_STATUSES = {"done", "completed", "cancelled"}


def _get_timezone() -> ZoneInfo:
    try:
        return ZoneInfo(settings.REMINDER_TIMEZONE)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def run_deadline_reminders(db: Session, now: datetime | None = None) -> int:
    """
    Scan upcoming planner task and spaced-revision deadlines, sending interval-based
    reminders (default 7, 3, 1 days before) with strict idempotency and status exclusions.
    """
    tz = _get_timezone()
    ref_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    today_local = ref_utc.astimezone(tz).date()
    intervals = set(settings.deadline_reminder_intervals)
    sent_count = 0

    # 1. Planner & linked roadmap task deadlines (`student_tasks`)
    task_rows = db.execute(
        select(StudentTask, User)
        .join(User, User.id == StudentTask.user_id)
        .where(
            User.is_active.is_(True),
            StudentTask.due_date.is_not(None),
            StudentTask.due_date >= today_local,
            StudentTask.status.notin_(list(COMPLETED_OR_CANCELLED_STATUSES)),
        )
    ).all()

    for task, user in task_rows:
        if task.due_date is None:
            continue
        days_left = (task.due_date - today_local).days
        if days_left not in intervals:
            continue
        rendered = render_deadline_reminder_email(
            full_name=user.full_name,
            item_title=task.title,
            item_kind="Study Planner Task",
            due_date_str=task.due_date.isoformat(),
            days_remaining=days_left,
            app_path="/planner",
        )
        row = enqueue_email(
            db,
            event_type="deadline_reminder",
            recipient_email=user.email,
            recipient_user_id=user.id,
            institution_id=user.institution_id,
            rendered=rendered,
            idempotency_key=f"deadline:task:{task.id}:{task.due_date.isoformat()}:{days_left}d",
            deliver_immediately=True,
        )
        if row is not None:
            sent_count += 1

    # 2. Spaced revision review deadlines (`revision_reviews`)
    rev_rows = db.execute(
        select(RevisionReview, User, Skill)
        .join(User, User.id == RevisionReview.user_id)
        .join(Skill, Skill.id == RevisionReview.skill_id)
        .where(
            User.is_active.is_(True),
            RevisionReview.next_review_due >= ref_utc,
        )
    ).all()

    for rev, user, skill in rev_rows:
        due_local = rev.next_review_due.astimezone(tz).date()
        days_left = (due_local - today_local).days
        if days_left not in intervals:
            continue
        rendered = render_deadline_reminder_email(
            full_name=user.full_name,
            item_title=f"Spaced Revision: {skill.name}",
            item_kind="Competency Revision",
            due_date_str=due_local.isoformat(),
            days_remaining=days_left,
            app_path="/roadmap",
        )
        row = enqueue_email(
            db,
            event_type="deadline_reminder",
            recipient_email=user.email,
            recipient_user_id=user.id,
            institution_id=user.institution_id,
            rendered=rendered,
            idempotency_key=f"deadline:revision:{rev.id}:{due_local.isoformat()}:{days_left}d",
            deliver_immediately=True,
        )
        if row is not None:
            sent_count += 1

    # 3. Bookmarked Opportunity deadlines (`opportunity_bookmarks` + `opportunities`)
    opp_rows = db.execute(
        select(Opportunity, User)
        .join(OpportunityBookmark, OpportunityBookmark.opportunity_id == Opportunity.id)
        .join(User, User.id == OpportunityBookmark.user_id)
        .where(
            User.is_active.is_(True),
            Opportunity.status == "active",
            Opportunity.deadline.is_not(None),
            Opportunity.deadline >= today_local,
        )
    ).all()

    for opp, user in opp_rows:
        if opp.deadline is None:
            continue
        days_left = (opp.deadline - today_local).days
        if days_left not in intervals:
            continue
        rendered = render_deadline_reminder_email(
            full_name=user.full_name,
            item_title=opp.title,
            item_kind=f"Bookmarked {opp.type.title()}",
            due_date_str=opp.deadline.isoformat(),
            days_remaining=days_left,
            app_path="/opportunities",
        )
        row = enqueue_email(
            db,
            event_type="deadline_reminder",
            recipient_email=user.email,
            recipient_user_id=user.id,
            institution_id=user.institution_id,
            rendered=rendered,
            idempotency_key=f"deadline:opp:{opp.id}:{user.id}:{opp.deadline.isoformat()}:{days_left}d",
            deliver_immediately=True,
        )
        if row is not None:
            sent_count += 1

    return sent_count
