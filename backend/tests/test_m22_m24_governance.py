from uuid import uuid4

from app.models.user import User
from tests.conftest import unique_email


def test_m22_accessibility_prefs_m23_tenant_isolation_and_m24_analytics(
    client, db_session, cleanup_users
):
    suffix = uuid4().hex[:8]
    super_email = unique_email("m23_super")
    admin_a_email = unique_email("m23_adm_a")
    admin_b_email = unique_email("m23_adm_b")
    stu_a_email = unique_email("m23_stu_a")
    cleanup_users.extend([super_email, admin_a_email, admin_b_email, stu_a_email])

    # Super admin creates Institution A & Institution B
    s_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Super Admin", "email": super_email, "password": "StrongPassword123!"},
    )
    s_user = db_session.query(User).filter(User.email == super_email).first()
    s_user.role = "super_admin"
    db_session.commit()
    s_headers = {"Authorization": f"Bearer {s_reg.json()['access_token']}"}

    inst_a_res = client.post(
        "/api/v1/institutions",
        headers=s_headers,
        json={"slug": f"inst-a-{suffix}", "name": f"College A {suffix}"},
    )
    assert inst_a_res.status_code == 201
    inst_a = inst_a_res.json()

    inst_b_res = client.post(
        "/api/v1/institutions",
        headers=s_headers,
        json={"slug": f"inst-b-{suffix}", "name": f"College B {suffix}"},
    )
    assert inst_b_res.status_code == 201
    inst_b = inst_b_res.json()

    # Institution A admin & student
    a_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Admin A", "email": admin_a_email, "password": "StrongPassword123!"},
    )
    a_user = db_session.query(User).filter(User.email == admin_a_email).first()
    a_user.role = "institution_admin"
    a_user.institution_id = inst_a["id"]
    db_session.commit()
    a_headers = {"Authorization": f"Bearer {a_reg.json()['access_token']}"}

    b_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Admin B", "email": admin_b_email, "password": "StrongPassword123!"},
    )
    b_user = db_session.query(User).filter(User.email == admin_b_email).first()
    b_user.role = "institution_admin"
    b_user.institution_id = inst_b["id"]
    db_session.commit()
    b_headers = {"Authorization": f"Bearer {b_reg.json()['access_token']}"}

    stu_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Student A", "email": stu_a_email, "password": "StrongPassword123!"},
    )
    stu_id = stu_reg.json()["user"]["id"]
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}
    client.put(
        "/api/v1/profile",
        headers=stu_headers,
        json={"target_career_slug": "embedded-systems-engineer", "weekly_hours": 10, "onboarding_completed": True},
    )

    # M22 accessibility & multilingual preferences
    pref_put = client.put(
        "/api/v1/preferences/accessibility",
        headers=stu_headers,
        json={"locale": "ta", "font_scale": 112, "high_contrast": True, "reduced_motion": True},
    )
    assert pref_put.status_code == 200
    assert pref_put.json()["locale"] == "ta"
    assert pref_put.json()["font_scale"] == 112

    # M23 Admin A creates cohort and enrolls Student A
    cohort = client.post(
        f"/api/v1/institutions/{inst_a['id']}/cohorts",
        headers=a_headers,
        json={"department_name": "ECE", "program_name": "B.Tech", "batch_year": 2027, "name": "ECE-2027"},
    )
    assert cohort.status_code == 201
    assert (
        client.post(
            f"/api/v1/institutions/{inst_a['id']}/cohorts/{cohort.json()['id']}/members",
            headers=a_headers,
            json={"user_id": stu_id, "member_role": "student"},
        ).status_code
        == 201
    )

    # Tenant isolation: Admin B CANNOT read Institution A overview or analytics (403)
    assert client.get(f"/api/v1/institutions/{inst_a['id']}/overview", headers=b_headers).status_code == 403
    assert client.get(f"/api/v1/analytics/institution/{inst_a['id']}", headers=b_headers).status_code == 403

    # M24 Student, Institutional aggregate, and Quality analytics
    stu_an = client.get("/api/v1/analytics/student", headers=stu_headers)
    assert stu_an.status_code == 200
    assert "metric_definitions" in stu_an.json()

    inst_an = client.get(f"/api/v1/analytics/institution/{inst_a['id']}", headers=a_headers)
    assert inst_an.status_code == 200
    assert inst_an.json()["student_count"] == 1
    assert "privacy_note" in inst_an.json()

    qual = client.get("/api/v1/analytics/quality", headers=a_headers)
    assert qual.status_code == 200
    assert qual.json()["total_domains"] >= 10
    assert qual.json()["total_careers"] >= 11
