from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.limiter import limiter
from app.db.session import SessionLocal
from app.email.provider import clear_mock_outbox
from app.main import app
from app.models.user import User


@pytest.fixture(autouse=True)
def force_mock_email_mode() -> Generator[None, None, None]:
    original_mode = settings.EMAIL_MODE
    settings.EMAIL_MODE = "mock"
    clear_mock_outbox()
    yield
    clear_mock_outbox()
    settings.EMAIL_MODE = original_mode


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> None:
    limiter.reset()
    limiter.enabled = False
    yield
    limiter.enabled = True


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def cleanup_users(db_session: Session) -> Generator[list[str], None, None]:
    emails: list[str] = []
    yield emails
    if emails:
        for email in emails:
            user = db_session.query(User).filter(User.email == email.lower()).first()
            if user is not None:
                db_session.delete(user)
        db_session.commit()


def unique_email(prefix: str = "student") -> str:
    return f"{prefix}.{uuid4().hex[:10]}@campus360.in"
