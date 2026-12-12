import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.email.provider import get_email_provider, sanitize_header_text
from app.email.templates import RenderedEmail
from app.models.email_automation import EmailActionToken, EmailOutbox
from app.models.user import User

logger = logging.getLogger("campus360.email")


def generate_raw_token() -> str:
    """Generate a cryptographically secure URL-safe token."""
    return secrets.token_urlsafe(32)


def hash_action_token(raw_token: str) -> str:
    """Hash a raw token with SHA-256 so raw tokens are never stored in DB."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_action_token(
    db: Session,
    *,
    user: User,
    purpose: str,
    expires_minutes: int,
    invalidate_existing: bool = True,
) -> tuple[str, EmailActionToken]:
    """Create a single-use, hashed action token for `email_verification` or `password_reset`."""
    now = datetime.now(timezone.utc)
    if invalidate_existing:
        existing_unused = db.scalars(
            select(EmailActionToken).where(
                EmailActionToken.user_id == user.id,
                EmailActionToken.purpose == purpose,
                EmailActionToken.used_at.is_(None),
            )
        ).all()
        for tok in existing_unused:
            tok.used_at = now

    raw_token = generate_raw_token()
    token_row = EmailActionToken(
        user_id=user.id,
        purpose=purpose,
        token_hash=hash_action_token(raw_token),
        expires_at=now + timedelta(minutes=expires_minutes),
    )
    db.add(token_row)
    db.commit()
    db.refresh(token_row)
    return raw_token, token_row


def _deliver_outbox_row(db: Session, row: EmailOutbox) -> bool:
    """Attempt immediate delivery for a single EmailOutbox row with bounded retry tracking."""
    now = datetime.now(timezone.utc)
    provider = get_email_provider()
    result = provider.send(
        to_email=row.recipient_email,
        subject=row.subject,
        html_body=row.html_body,
        text_body=row.text_body,
    )
    row.attempt_count += 1
    if result.success:
        row.status = "mocked" if result.mode == "mock" else "sent"
        row.provider_message_id = result.provider_message_id
        row.sent_at = now
        row.next_retry_at = None
        row.last_error = None
        db.commit()
        return True

    row.status = "failed"
    row.last_error = (result.error or "Unknown provider error")[:500]
    if row.attempt_count < row.max_attempts:
        backoff_seconds = 60 * (2 ** max(0, row.attempt_count - 1))
        row.next_retry_at = now + timedelta(seconds=backoff_seconds)
    else:
        row.next_retry_at = None
    db.commit()
    return False


def deliver_outbox_by_id(outbox_id: UUID) -> None:
    """Background task delivery entry point opening its own short-lived DB session."""
    db = SessionLocal()
    try:
        row = db.scalar(select(EmailOutbox).where(EmailOutbox.id == outbox_id))
        if row is not None and row.status in ("pending", "failed"):
            _deliver_outbox_row(db, row)
    except Exception as exc:
        logger.warning("Background email delivery failed: id=%s err=%s", outbox_id, type(exc).__name__)
    finally:
        db.close()


def enqueue_email(
    db: Session,
    *,
    event_type: str,
    recipient_email: str,
    rendered: RenderedEmail,
    idempotency_key: str | None = None,
    recipient_user_id: UUID | None = None,
    institution_id: UUID | None = None,
    background_tasks: BackgroundTasks | None = None,
    deliver_immediately: bool = False,
) -> EmailOutbox | None:
    """
    Persist an idempotent EmailOutbox entry and dispatch delivery safely.
    Returns None if `idempotency_key` already exists (duplicate suppressed).
    """
    clean_email = sanitize_header_text(recipient_email).lower()
    if idempotency_key:
        existing = db.scalar(
            select(EmailOutbox).where(EmailOutbox.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return None

    row = EmailOutbox(
        idempotency_key=idempotency_key,
        event_type=event_type,
        recipient_user_id=recipient_user_id,
        recipient_email=clean_email,
        institution_id=institution_id,
        subject=sanitize_header_text(rendered.subject)[:240],
        html_body=rendered.html_body,
        text_body=rendered.text_body,
        status="pending",
        max_attempts=settings.EMAIL_MAX_RETRIES,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None
    db.refresh(row)

    # In mock mode or explicit synchronous delivery, send immediately;
    # in live Resend HTTP mode with BackgroundTasks, dispatch non-blockingly.
    if deliver_immediately or background_tasks is None or settings.effective_email_mode == "mock":
        _deliver_outbox_row(db, row)
    else:
        background_tasks.add_task(deliver_outbox_by_id, row.id)

    return row


def process_pending_retries(db: Session, now: datetime | None = None) -> int:
    """Retry failed/pending EmailOutbox messages eligible for retry."""
    ref_now = now or datetime.now(timezone.utc)
    due_rows = db.scalars(
        select(EmailOutbox)
        .where(
            EmailOutbox.status.in_(["pending", "failed"]),
            EmailOutbox.attempt_count < EmailOutbox.max_attempts,
            (EmailOutbox.next_retry_at.is_(None)) | (EmailOutbox.next_retry_at <= ref_now),
        )
        .order_by(EmailOutbox.created_at.asc())
        .limit(50)
    ).all()

    delivered = 0
    for row in due_rows:
        if _deliver_outbox_row(db, row):
            delivered += 1
    return delivered
