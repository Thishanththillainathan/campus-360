from datetime import datetime, timezone
from uuid import uuid4

from app.email.notifications import run_periodic_admin_reports
from app.email.provider import MOCK_SENT_EMAILS
from app.models.email_automation import EmailOutbox
from app.models.governance import Institution
from app.models.user import User
from tests.conftest import unique_email


def _register_user(client, db_session, cleanup_users, prefix: str, role: str = "student", inst_id=None):
    email = unique_email(prefix)
    cleanup_users.append(email)
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": f"User {prefix}", "email": email, "password": "StrongPassword123!"},
    )
    assert res.status_code == 201
    user_id = res.json()["user"]["id"]
    if role != "student" or inst_id is not None:
        user = db_session.query(User).filter(User.email == email).first()
        user.role = role
        user.institution_id = inst_id
        db_session.commit()
    return email, user_id, {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_admin_notifications_and_periodic_reports_tenant_isolation_and_dedup(
    client, db_session, cleanup_users
):
    suffix = uuid4().hex[:8]
    _, _, super_headers = _register_user(client, db_session, cleanup_users, "adm_sup", "super_admin")

    inst_a = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"rep-inst-a-{suffix}", "name": f"Report College A {suffix}"},
    ).json()
    inst_b = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"rep-inst-b-{suffix}", "name": f"Report College B {suffix}"},
    ).json()

    admin_a_email, _, _ = _register_user(
        client, db_session, cleanup_users, "rep_adm_a", "institution_admin", inst_a["id"]
    )
    admin_b_email, _, _ = _register_user(
        client, db_session, cleanup_users, "rep_adm_b", "institution_admin", inst_b["id"]
    )
    stu_a_email, _, stu_a_headers = _register_user(
        client, db_session, cleanup_users, "rep_stu_a", "student", inst_a["id"]
    )

    # Unauthorized non-admin cannot trigger admin email ops
    assert client.post("/api/v1/email/admin/run-reports", headers=stu_a_headers).status_code == 403

    # Student A submits assessment & project -> Institution A admin notified, Institution B admin NOT notified
    MOCK_SENT_EMAILS.clear()
    tmpl = client.get("/api/v1/assessments/templates").json()[0]
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=stu_a_headers,
        json={"template_id": tmpl["id"], "response_text": "Detailed report submission evidence."},
    )
    assert sub.status_code == 201

    assert any(
        m["to"] == admin_a_email and "assessment submission" in m["subject"].lower()
        for m in MOCK_SENT_EMAILS
    )
    assert not any(m["to"] == admin_b_email for m in MOCK_SENT_EMAILS)

    # Periodic aggregated report delivery
    MOCK_SENT_EMAILS.clear()
    fixed_now = datetime.now(timezone.utc)
    sent_count = run_periodic_admin_reports(db_session, now=fixed_now)
    assert sent_count >= 2

    rep_a = [m for m in MOCK_SENT_EMAILS if m["to"] == admin_a_email and "Activity Report" in m["subject"]]
    rep_b = [m for m in MOCK_SENT_EMAILS if m["to"] == admin_b_email and "Activity Report" in m["subject"]]
    assert len(rep_a) == 1
    assert len(rep_b) == 1

    # Institution A report shows 1 assessment submission and never leaks student email PII
    assert "Assessment Submissions: 1" in rep_a[0]["text"]
    assert stu_a_email not in rep_a[0]["text"]
    # Institution B report shows 0 assessment submissions (strict tenant isolation)
    assert "Assessment Submissions: 0" in rep_b[0]["text"]
    assert inst_a["name"] not in rep_b[0]["text"]

    # Unauthorized student never receives admin reports
    assert not any(m["to"] == stu_a_email and "Activity Report" in m["subject"] for m in MOCK_SENT_EMAILS)

    # Duplicate report delivery prevented within same period
    MOCK_SENT_EMAILS.clear()
    assert run_periodic_admin_reports(db_session, now=fixed_now) == 0

    # Clean up test institutions & outbox rows
    db_session.query(EmailOutbox).filter(
        EmailOutbox.recipient_email.in_([admin_a_email, admin_b_email, stu_a_email])
    ).delete(synchronize_session=False)
    db_session.query(Institution).filter(Institution.id.in_([inst_a["id"], inst_b["id"]])).delete(
        synchronize_session=False
    )
    db_session.commit()
