from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from app.core.config import settings
from app.core.limiter import limiter
from app.core.security import verify_password
from app.email.provider import MOCK_SENT_EMAILS, ResendEmailProvider
from app.email.service import hash_action_token, process_pending_retries
from app.email.templates import render_verification_email
from app.models.email_automation import EmailActionToken, EmailOutbox
from app.models.user import User
from tests.conftest import unique_email


def _extract_token_from_email(email_entry: dict) -> str:
    marker = "token="
    text = email_entry["text"]
    idx = text.index(marker)
    url_part = text[idx:].split()[0]
    parsed = urlparse(f"https://example.com/?{url_part}")
    return parse_qs(parsed.query)["token"][0]


def test_email_verification_valid_expired_reused_and_invalid_tokens(
    client, db_session, cleanup_users
):
    email = unique_email("verify")
    cleanup_users.append(email)

    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Verify Learner", "email": email, "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["email_verified"] is False

    sent_verify = [m for m in MOCK_SENT_EMAILS if m["to"] == email and "Verify" in m["subject"]]
    assert len(sent_verify) == 1
    raw_token = _extract_token_from_email(sent_verify[0])

    # Raw token is NOT stored in plaintext in DB
    token_row = db_session.query(EmailActionToken).filter(
        EmailActionToken.token_hash == hash_action_token(raw_token)
    ).first()
    assert token_row is not None
    assert token_row.token_hash != raw_token

    # Invalid token rejected
    bad = client.post("/api/v1/auth/verify-email", json={"token": "invalid-token-value-123456"})
    assert bad.status_code == 400

    # Valid verification succeeds
    ok = client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert ok.status_code == 200
    assert ok.json()["email_verified"] is True

    user = db_session.query(User).filter(User.email == email).first()
    db_session.refresh(user)
    assert user.email_verified is True

    # Reused token rejected
    reused = client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert reused.status_code == 400

    # Expired token rejected
    user.email_verified = False
    db_session.commit()
    client.post("/api/v1/auth/resend-verification", json={"email": email})
    latest_verify = [m for m in MOCK_SENT_EMAILS if m["to"] == email and "Verify" in m["subject"]][-1]
    exp_token = _extract_token_from_email(latest_verify)
    exp_row = db_session.query(EmailActionToken).filter(
        EmailActionToken.token_hash == hash_action_token(exp_token)
    ).first()
    exp_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()

    exp_res = client.post("/api/v1/auth/verify-email", json={"token": exp_token})
    assert exp_res.status_code == 400


def test_password_reset_enumeration_protection_hashing_expiry_and_rate_limit(
    client, db_session, cleanup_users
):
    email = unique_email("pwreset")
    cleanup_users.append(email)
    old_pw = "InitialPassword123!"
    new_pw = "UpdatedStrongPass456!"

    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Reset Learner", "email": email, "password": old_pw},
    )
    assert reg.status_code == 201

    # Account enumeration protection: unknown email returns identical generic 200
    unknown_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "does.not.exist@campus360.in"},
    )
    known_res = client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert unknown_res.status_code == 200
    assert known_res.status_code == 200
    assert unknown_res.json()["message"] == known_res.json()["message"]

    reset_msgs = [m for m in MOCK_SENT_EMAILS if m["to"] == email and "Reset" in m["subject"]]
    assert len(reset_msgs) == 1
    assert old_pw not in reset_msgs[0]["text"]
    reset_token = _extract_token_from_email(reset_msgs[0])

    # Valid password reset updates bcrypt hash and invalidates token
    reset_ok = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": new_pw},
    )
    assert reset_ok.status_code == 200

    user = db_session.query(User).filter(User.email == email).first()
    db_session.refresh(user)
    assert verify_password(new_pw, user.hashed_password)
    assert not verify_password(old_pw, user.hashed_password)

    # Old password fails, new password succeeds
    assert (
        client.post("/api/v1/auth/login", json={"email": email, "password": old_pw}).status_code
        == 401
    )
    assert (
        client.post("/api/v1/auth/login", json={"email": email, "password": new_pw}).status_code
        == 200
    )

    # Single-use reset token cannot be reused
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={"token": reset_token, "new_password": "AnotherPass789!"},
        ).status_code
        == 400
    )

    # Expired reset token rejected
    client.post("/api/v1/auth/forgot-password", json={"email": email})
    latest_reset = [m for m in MOCK_SENT_EMAILS if m["to"] == email and "Reset" in m["subject"]][-1]
    exp_token = _extract_token_from_email(latest_reset)
    exp_row = db_session.query(EmailActionToken).filter(
        EmailActionToken.token_hash == hash_action_token(exp_token)
    ).first()
    exp_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=2)
    db_session.commit()
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={"token": exp_token, "new_password": "AnotherPass789!"},
        ).status_code
        == 400
    )

    # Rate limiting enforced on resend-verification (3/minute)
    limiter.enabled = True
    try:
        statuses = [
            client.post("/api/v1/auth/resend-verification", json={"email": email}).status_code
            for _ in range(4)
        ]
        assert 429 in statuses
    finally:
        limiter.enabled = False
        limiter.reset()


def test_resend_provider_mocked_http_and_retry_recovery(db_session, monkeypatch):
    # Verify ResendEmailProvider sends sanitized payload without real network calls
    captured = {}

    class _FakeResponse:
        status_code = 200

        def json(self):
            return {"id": "re_msg_12345"}

    def _fake_post(self, url, json, headers):
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        return _FakeResponse()

    import httpx

    monkeypatch.setattr(httpx.Client, "post", _fake_post)
    provider = ResendEmailProvider(api_key="test_key_only", from_address="Campus 360 <onboarding@resend.dev>")
    res = provider.send(
        to_email="student@campus360.in",
        subject="Hello\r\nBcc: attacker@evil.com",
        html_body="<p>Hi</p>",
        text_body="Hi",
    )
    assert res.success is True
    assert res.provider_message_id == "re_msg_12345"
    assert captured["url"] == "https://api.resend.com/emails"
    assert "\r" not in captured["json"]["subject"]
    assert "\n" not in captured["json"]["subject"]

    # Verify bounded retry recovery on EmailOutbox row
    rendered = render_verification_email("Retry User", "http://localhost:5173/verify-email?token=abc", 60)
    outbox = EmailOutbox(
        idempotency_key=f"retry_test_{datetime.now(timezone.utc).timestamp()}",
        event_type="email_verification",
        recipient_email="retry@campus360.in",
        subject=rendered.subject,
        html_body=rendered.html_body,
        text_body=rendered.text_body,
        status="failed",
        attempt_count=1,
        max_attempts=settings.EMAIL_MAX_RETRIES,
        next_retry_at=datetime.now(timezone.utc) - timedelta(seconds=10),
    )
    db_session.add(outbox)
    db_session.commit()
    try:
        delivered = process_pending_retries(db_session)
        assert delivered >= 1
        db_session.refresh(outbox)
        assert outbox.status == "mocked"
        assert outbox.attempt_count == 2
    finally:
        db_session.delete(outbox)
        db_session.commit()
