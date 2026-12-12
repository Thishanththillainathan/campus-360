from uuid import uuid4

from app.models.ecosystem import AuditLog
from app.models.user import User
from tests.conftest import unique_email


def _register_with_role(
    client,
    db_session,
    cleanup_users: list[str],
    prefix: str,
    role: str = "student",
    institution_id: str | None = None,
) -> tuple[str, dict[str, str]]:
    email = unique_email(prefix)
    cleanup_users.append(email)
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"User {prefix}",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    user_id = res.json()["user"]["id"]
    if role != "student" or institution_id is not None:
        user = db_session.query(User).filter(User.email == email).first()
        user.role = role
        if institution_id is not None:
            user.institution_id = institution_id
        db_session.commit()
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
    return user_id, headers


def test_cross_institution_assessment_and_project_reviewer_authorization(
    client, db_session, cleanup_users
):
    suffix = uuid4().hex[:8]
    _, super_headers = _register_with_role(client, db_session, cleanup_users, "sec_sup", "super_admin")

    inst_a = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"sec-inst-a-{suffix}", "name": f"Sec Inst A {suffix}"},
    ).json()
    inst_b = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"sec-inst-b-{suffix}", "name": f"Sec Inst B {suffix}"},
    ).json()

    stu_a_id, stu_a_headers = _register_with_role(
        client, db_session, cleanup_users, "sec_stu_a", "student", inst_a["id"]
    )
    _, fac_a_headers = _register_with_role(
        client, db_session, cleanup_users, "sec_fac_a", "faculty", inst_a["id"]
    )
    _, fac_b_headers = _register_with_role(
        client, db_session, cleanup_users, "sec_fac_b", "faculty", inst_b["id"]
    )
    _, fac_ext_headers = _register_with_role(
        client, db_session, cleanup_users, "sec_fac_ext", "faculty", None
    )

    client.put(
        "/api/v1/profile",
        headers=stu_a_headers,
        json={
            "target_career_slug": "embedded-systems-engineer",
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )

    # 1. Assessment submission & cross-tenant reviewer isolation
    tmpl = client.get("/api/v1/assessments/templates").json()[0]
    assess_sub = client.post(
        "/api/v1/assessments/submit",
        headers=stu_a_headers,
        json={
            "template_id": tmpl["id"],
            "response_text": "Implemented deterministic ring buffer with ISR safety.",
            "self_check_scores": {},
        },
    )
    assert assess_sub.status_code == 201
    assess_sub_id = assess_sub.json()["id"]

    # Institution B faculty and unaffiliated faculty are blocked (403)
    assert (
        client.post(
            f"/api/v1/assessments/submissions/{assess_sub_id}/verify",
            headers=fac_b_headers,
            json={"score_percent": 90.0, "feedback": "Cross-tenant attempt"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/assessments/submissions/{assess_sub_id}/verify",
            headers=fac_ext_headers,
            json={"score_percent": 90.0, "feedback": "External reviewer attempt"},
        ).status_code
        == 403
    )

    # Same-institution faculty succeeds (200) and records AuditLog
    ok_assess = client.post(
        f"/api/v1/assessments/submissions/{assess_sub_id}/verify",
        headers=fac_a_headers,
        json={"score_percent": 88.0, "feedback": "Verified within Institution A"},
    )
    assert ok_assess.status_code == 200
    assert ok_assess.json()["status"] == "verified"

    # 2. Lab project submission & cross-tenant reviewer isolation
    project = client.get("/api/v1/projects").json()[0]
    proj_sub = client.post(
        "/api/v1/projects/submissions",
        headers=stu_a_headers,
        json={
            "project_id": project["id"],
            "artifact_url": "https://github.com/campus360-test/uart-ring-buffer",
            "summary_text": "Verified deterministic unit tests and documentation.",
        },
    )
    assert proj_sub.status_code == 201
    proj_sub_id = proj_sub.json()["id"]

    assert (
        client.post(
            f"/api/v1/projects/submissions/{proj_sub_id}/review",
            headers=fac_b_headers,
            json={"score_percent": 95.0, "feedback": "Cross-tenant review", "verified": True},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/projects/submissions/{proj_sub_id}/review",
            headers=fac_ext_headers,
            json={"score_percent": 95.0, "feedback": "External review", "verified": True},
        ).status_code
        == 403
    )

    ok_proj = client.post(
        f"/api/v1/projects/submissions/{proj_sub_id}/review",
        headers=fac_a_headers,
        json={"score_percent": 92.0, "feedback": "Verified within Institution A", "verified": True},
    )
    assert ok_proj.status_code == 200
    assert ok_proj.json()["status"] == "verified"

    # Verify AuditLog entries were created for both reviews scoped to inst_a
    audit_actions = {
        row.action
        for row in db_session.query(AuditLog)
        .filter(AuditLog.resource_id.in_([assess_sub_id, proj_sub_id]))
        .all()
    }
    assert "assessment_submission_verified" in audit_actions
    assert "project_submission_reviewed" in audit_actions
    assert stu_a_id


def test_institution_analytics_enforces_k3_cohort_privacy_threshold(
    client, db_session, cleanup_users
):
    suffix = uuid4().hex[:8]
    _, super_headers = _register_with_role(client, db_session, cleanup_users, "k3_sup", "super_admin")

    inst = client.post(
        "/api/v1/institutions",
        headers=super_headers,
        json={"slug": f"k3-inst-{suffix}", "name": f"K3 Inst {suffix}"},
    ).json()
    _, admin_headers = _register_with_role(
        client, db_session, cleanup_users, "k3_adm", "institution_admin", inst["id"]
    )
    cohort = client.post(
        f"/api/v1/institutions/{inst['id']}/cohorts",
        headers=admin_headers,
        json={"department_name": "CSE", "program_name": "B.Tech", "batch_year": 2027, "name": "CSE-2027"},
    ).json()

    # Enroll 2 students (< 3): aggregate coverage metrics must be suppressed
    for idx in range(2):
        stu_id, stu_headers = _register_with_role(
            client, db_session, cleanup_users, f"k3_stu_{idx}", "student", inst["id"]
        )
        client.put(
            "/api/v1/profile",
            headers=stu_headers,
            json={
                "target_career_slug": "full-stack-web-developer",
                "weekly_hours": 10,
                "onboarding_completed": True,
            },
        )
        assert (
            client.post(
                f"/api/v1/institutions/{inst['id']}/cohorts/{cohort['id']}/members",
                headers=admin_headers,
                json={"user_id": stu_id, "member_role": "student"},
            ).status_code
            == 201
        )

    suppressed = client.get(f"/api/v1/analytics/institution/{inst['id']}", headers=admin_headers)
    assert suppressed.status_code == 200
    s_data = suppressed.json()
    assert s_data["student_count"] == 2
    assert s_data["min_cohort_size"] == 3
    assert s_data["privacy_suppressed"] is True
    assert s_data["mean_claimed_coverage"] is None
    assert s_data["mean_evidenced_coverage"] is None
    assert s_data["total_evidence_items"] is None

    # Enroll 3rd student (k >= 3): aggregate coverage metrics become visible
    stu3_id, stu3_headers = _register_with_role(
        client, db_session, cleanup_users, "k3_stu_2", "student", inst["id"]
    )
    client.put(
        "/api/v1/profile",
        headers=stu3_headers,
        json={
            "target_career_slug": "full-stack-web-developer",
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )
    assert (
        client.post(
            f"/api/v1/institutions/{inst['id']}/cohorts/{cohort['id']}/members",
            headers=admin_headers,
            json={"user_id": stu3_id, "member_role": "student"},
        ).status_code
        == 201
    )

    visible = client.get(f"/api/v1/analytics/institution/{inst['id']}", headers=admin_headers)
    assert visible.status_code == 200
    v_data = visible.json()
    assert v_data["student_count"] == 3
    assert v_data["privacy_suppressed"] is False
    assert isinstance(v_data["mean_claimed_coverage"], float)
    assert isinstance(v_data["mean_evidenced_coverage"], float)
    assert isinstance(v_data["total_evidence_items"], int)
