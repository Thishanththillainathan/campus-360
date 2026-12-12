from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from app.email.provider import MOCK_SENT_EMAILS
from app.email.reminders import run_deadline_reminders
from app.email.scheduler import run_scheduled_email_jobs_once, try_acquire_lease
from app.email.service import enqueue_email
from app.email.templates import render_assessment_submitted_email
from app.models.advanced_learning import RevisionReview
from app.models.career import Skill
from app.models.email_automation import EmailOutbox, SchedulerLease
from app.models.roadmap import StudentTask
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


def test_assessment_and_project_status_emails_idempotency_and_tenant_isolation(
    client, db_session, cleanup_users
):
    suffix = uuid4().hex[:8]
    _, _, super_headers = _register_user(client, db_session, cleanup_users, "em_sup", "super_admin")
    inst_a = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"em-inst-a-{suffix}", "name": f"Email Inst A {suffix}"},
    ).json()
    inst_b = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"em-inst-b-{suffix}", "name": f"Email Inst B {suffix}"},
    ).json()

    stu_email, _, stu_headers = _register_user(
        client, db_session, cleanup_users, "em_stu_a", "student", inst_a["id"]
    )
    _, _, fac_a_headers = _register_user(
        client, db_session, cleanup_users, "em_fac_a", "faculty", inst_a["id"]
    )
    _, _, fac_b_headers = _register_user(
        client, db_session, cleanup_users, "em_fac_b", "faculty", inst_b["id"]
    )

    # 1. Assessment submission -> confirmation email
    tmpl = client.get("/api/v1/assessments/templates").json()[0]
    sub_res = client.post(
        "/api/v1/assessments/submit",
        headers=stu_headers,
        json={"template_id": tmpl["id"], "response_text": "Structured rubric response text."},
    )
    assert sub_res.status_code == 201
    sub_id = sub_res.json()["id"]
    assert any(
        m["to"] == stu_email and "Assessment submitted" in m["subject"]
        for m in MOCK_SENT_EMAILS
    )

    # Cross-institution reviewer blocked -> NO status email sent
    before_count = len(MOCK_SENT_EMAILS)
    assert (
        client.post(
            f"/api/v1/assessments/submissions/{sub_id}/verify",
            headers=fac_b_headers,
            json={"score_percent": 90.0, "feedback": "Unauthorized cross-tenant"},
        ).status_code
        == 403
    )
    assert len(MOCK_SENT_EMAILS) == before_count

    # Authorized same-institution review (verified) -> status email with feedback
    ver_res = client.post(
        f"/api/v1/assessments/submissions/{sub_id}/verify",
        headers=fac_a_headers,
        json={"score_percent": 92.0, "feedback": "Great work on all criteria."},
    )
    assert ver_res.status_code == 200
    assert any(
        m["to"] == stu_email
        and "Assessment Verified" in m["subject"]
        and "Great work on all criteria." in m["text"]
        for m in MOCK_SENT_EMAILS
    )

    # Duplicate event prevention via idempotency_key
    dup_key = f"assessment_submitted:{sub_id}"
    dup_row = enqueue_email(
        db_session,
        event_type="assessment_submitted",
        recipient_email=stu_email,
        rendered=render_assessment_submitted_email("Test", tmpl["title"], tmpl["assessment_type"], "Skill"),
        idempotency_key=dup_key,
    )
    assert dup_row is None

    # 2. Project submission -> confirmation email + approved/revision status emails
    proj = client.get("/api/v1/projects").json()[0]
    proj_sub = client.post(
        "/api/v1/projects/submissions",
        headers=stu_headers,
        json={
            "project_id": proj["id"],
            "artifact_url": "https://github.com/campus360/sample-lab",
            "summary_text": "Completed hardware prototype and test results.",
        },
    )
    assert proj_sub.status_code == 201
    proj_sub_id = proj_sub.json()["id"]
    assert any(
        m["to"] == stu_email and "Project submitted" in m["subject"]
        for m in MOCK_SENT_EMAILS
    )

    # Revision requested
    rev_req = client.post(
        f"/api/v1/projects/submissions/{proj_sub_id}/review",
        headers=fac_a_headers,
        json={"score_percent": 55.0, "feedback": "Add oscilloscope capture.", "verified": False},
    )
    assert rev_req.status_code == 200
    assert any(
        m["to"] == stu_email
        and "Revision Requested" in m["subject"]
        and "Add oscilloscope capture." in m["text"]
        for m in MOCK_SENT_EMAILS
    )

    # Project approved
    rev_ok = client.post(
        f"/api/v1/projects/submissions/{proj_sub_id}/review",
        headers=fac_a_headers,
        json={"score_percent": 94.0, "feedback": "Approved with clean measurements.", "verified": True},
    )
    assert rev_ok.status_code == 200
    assert any(
        m["to"] == stu_email
        and "Approved & Verified" in m["subject"]
        and "Approved with clean measurements." in m["text"]
        for m in MOCK_SENT_EMAILS
    )


def test_deadline_reminders_intervals_exclusions_dedup_and_scheduler(
    client, db_session, cleanup_users
):
    stu_email, stu_id, _ = _register_user(client, db_session, cleanup_users, "rem_stu")
    today = date(2026, 12, 12)
    ref_now = datetime(2026, 12, 12, 9, 0, tzinfo=timezone.utc)

    tasks = [
        StudentTask(user_id=stu_id, title="Task 7d", due_date=today + timedelta(days=7), status="todo"),
        StudentTask(user_id=stu_id, title="Task 3d", due_date=today + timedelta(days=3), status="in_progress"),
        StudentTask(user_id=stu_id, title="Task 1d", due_date=today + timedelta(days=1), status="todo"),
        StudentTask(user_id=stu_id, title="Completed Task", due_date=today + timedelta(days=1), status="done"),
        StudentTask(user_id=stu_id, title="Expired Task", due_date=today - timedelta(days=1), status="todo"),
        StudentTask(user_id=stu_id, title="Non-interval Task", due_date=today + timedelta(days=5), status="todo"),
    ]
    for t in tasks:
        db_session.add(t)

    skill = db_session.query(Skill).first()
    rev = RevisionReview(
        user_id=stu_id,
        skill_id=skill.id,
        last_reviewed_at=ref_now - timedelta(days=4),
        next_review_due=ref_now + timedelta(days=3),
        review_count=1,
    )
    db_session.add(rev)
    db_session.commit()

    MOCK_SENT_EMAILS.clear()
    sent_first = run_deadline_reminders(db_session, now=ref_now)
    assert sent_first >= 4  # 7d task, 3d task, 1d task, 3d revision

    subjects = [m["subject"] for m in MOCK_SENT_EMAILS if m["to"] == stu_email]
    assert any("Task 7d" in s and "7 days" in s for s in subjects)
    assert any("Task 3d" in s and "3 days" in s for s in subjects)
    assert any("Task 1d" in s and "1 day" in s for s in subjects)
    assert any(skill.name in s for s in subjects)
    assert not any("Completed Task" in s for s in subjects)
    assert not any("Expired Task" in s for s in subjects)
    assert not any("Non-interval Task" in s for s in subjects)

    # Running again in same interval produces 0 duplicates
    MOCK_SENT_EMAILS.clear()
    assert run_deadline_reminders(db_session, now=ref_now) == 0

    # Distributed lease test across two simulated instances
    lease_name = f"test_lease_{uuid4().hex[:6]}"
    assert try_acquire_lease(db_session, job_name=lease_name, ttl_seconds=120, instance_id="inst-1", now=ref_now) is True
    assert try_acquire_lease(db_session, job_name=lease_name, ttl_seconds=120, instance_id="inst-2", now=ref_now) is False

    # Scheduler execution smoke test
    summary = run_scheduled_email_jobs_once(db_session, now=ref_now, bypass_lease=True)
    assert set(summary.keys()) == {"reminders_sent", "reports_sent", "retries_delivered"}

    db_session.query(SchedulerLease).filter(SchedulerLease.job_name == lease_name).delete()
    db_session.query(EmailOutbox).filter(EmailOutbox.recipient_email == stu_email).delete()
    db_session.commit()
