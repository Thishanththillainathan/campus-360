"""Phase 1 tests: Career Intelligence (M9), Verified Digital Credentials (M10), Admin Governance (M16)."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.core.security import create_access_token, hash_password
from app.engine.readiness import ReadinessWeights, compute_career_readiness_score
from app.models.achievements import AchievementDefinition
from app.models.credentials import CredentialRecord
from app.models.user import User
from app.utils.qr_svg import generate_qr_svg


def test_readiness_score_engine_distinguishes_verified_and_pending():
    res_pending_only = compute_career_readiness_score(
        evidenced_coverage=50.0,
        required_skill_count=4,
        passed_assessments_count=2,
        avg_best_quiz_score=80.0,
        approved_project_skills_count=0,
        pending_project_count=2,
        verified_certificates_count=0,
        pending_certificates_count=3,
        best_placement_score=70.0,
        completed_prep_tasks=2,
        total_prep_tasks=4,
        completed_roadmap_items=1,
        total_roadmap_items=2,
        weights=ReadinessWeights(),
    )
    assert res_pending_only.projects_score == 0.0
    assert res_pending_only.certificates_score == 0.0
    assert "awaiting review" in res_pending_only.components[2].explanation
    assert "pending verification" in res_pending_only.components[3].explanation

    res_verified = compute_career_readiness_score(
        evidenced_coverage=50.0,
        required_skill_count=4,
        passed_assessments_count=2,
        avg_best_quiz_score=80.0,
        approved_project_skills_count=3,
        pending_project_count=0,
        verified_certificates_count=2,
        pending_certificates_count=0,
        best_placement_score=70.0,
        completed_prep_tasks=2,
        total_prep_tasks=4,
        completed_roadmap_items=1,
        total_roadmap_items=2,
    )
    assert res_verified.projects_score == 100.0
    assert res_verified.certificates_score == 100.0
    assert res_verified.total_score > res_pending_only.total_score


def test_qr_svg_generation_produces_valid_svg():
    svg = generate_qr_svg("/verify/C360-CERT-1234567890", size_px=180)
    assert svg.startswith("<svg")
    assert "</svg>" in svg
    assert "<rect" in svg
    assert "QR Verification Code" in svg


def _register_and_login_student(client, email: str, name: str = "Phase1 Student") -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": name},
    )
    assert resp.status_code == 201, resp.text
    prof_res = client.put(
        "/api/v1/profile",
        headers={"Authorization": f"Bearer {resp.json()['access_token']}"},
        json={"target_career_slug": "embedded-systems-engineer", "weekly_hours": 10},
    )
    assert prof_res.status_code == 200, prof_res.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_phase1_career_intelligence_credentials_and_admin_workflow(
    client, db_session, cleanup_users
):
    student_email = f"p1_student_{uuid4().hex[:8]}@example.com"
    admin_email = f"p1_admin_{uuid4().hex[:8]}@example.com"
    cleanup_users.extend([student_email, admin_email])

    student_headers = _register_and_login_student(client, student_email, "Aarav Student")

    # Create admin directly in DB
    admin_user = User(
        email=admin_email,
        full_name="Campus Reviewer Admin",
        hashed_password=hash_password("AdminPass123!"),
        role="campus_admin",
        email_verified=True,
        is_active=True,
    )
    db_session.add(admin_user)
    db_session.commit()
    db_session.refresh(admin_user)
    token, _, _ = create_access_token(str(admin_user.id))
    admin_headers = {"Authorization": f"Bearer {token}"}

    # 1. Career Intelligence dashboard & planner gap sync
    ci = client.get("/api/v1/career-intelligence/me", headers=student_headers)
    assert ci.status_code == 200, ci.text
    ci_data = ci.json()
    assert ci_data["career_slug"] == "embedded-systems-engineer"
    assert "readiness_score" in ci_data
    assert len(ci_data["components"]) == 6
    assert len(ci_data["skills"]) >= 3

    first_gap_slug = ci_data["skills"][0]["skill_slug"]
    add_plan = client.post(
        f"/api/v1/career-intelligence/gaps/{first_gap_slug}/add-to-planner",
        headers=student_headers,
    )
    assert add_plan.status_code == 201, add_plan.text

    # Student cannot change global readiness weights
    forb_w = client.put(
        "/api/v1/career-intelligence/weights",
        headers=student_headers,
        json={
            "weight_verified_skills": 0.5,
            "weight_assessments": 0.1,
            "weight_projects": 0.1,
            "weight_certificates": 0.1,
            "weight_placement": 0.1,
            "weight_roadmap": 0.1,
        },
    )
    assert forb_w.status_code == 403

    # 2. Student adds certificate -> pending credential created -> NOT auto-verified
    cert_res = client.post(
        "/api/v1/passport/me/certificates",
        headers=student_headers,
        json={"title": "Embedded RTOS Cert", "issuer": "ARM Education"},
    )
    assert cert_res.status_code == 201, cert_res.text
    cert_id = cert_res.json()["id"]
    assert cert_res.json()["verification_status"] == "pending"

    creds_res = client.get("/api/v1/credentials/me", headers=student_headers)
    assert creds_res.status_code == 200
    creds = creds_res.json()
    assert len(creds) == 1
    assert creds[0]["status"] == "pending"
    cred_code = creds[0]["credential_code"]
    cred_id = creds[0]["id"]

    # Student cannot self-verify credential
    self_rev = client.post(
        f"/api/v1/credentials/{cred_id}/review",
        headers=student_headers,
        json={"status": "verified", "remarks": "self"},
    )
    assert self_rev.status_code == 403

    # Public verification shows pending & not authentic yet, AND exposes NO email PII
    pub_before = client.get(f"/api/v1/credentials/verify/{cred_code}")
    assert pub_before.status_code == 200
    assert pub_before.json()["is_authentic"] is False
    assert pub_before.json()["status"] == "pending"
    assert student_email not in pub_before.text

    # Student adds project & evidence
    proj_res = client.post(
        "/api/v1/projects",
        headers=student_headers,
        json={
            "title": "CAN Bus Telemetry Node",
            "description": "STM32 CAN bus frame monitor",
            "category": "Embedded",
            "technologies": ["C", "STM32"],
        },
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["id"]
    ev_res = client.post(
        f"/api/v1/projects/{proj_id}/evidence",
        headers=student_headers,
        json={
            "evidence_url": "https://github.com/example/can-node",
            "evidence_type": "repository",
            "description": "Firmware source",
        },
    )
    assert ev_res.status_code == 201
    ev_id = ev_res.json()["id"]

    # 3. Admin verifies certificate & approves project evidence
    ov = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert ov.status_code == 200
    assert ov.json()["pending_certificates"] >= 1
    assert ov.json()["pending_project_evidences"] >= 1

    rev_cert = client.post(
        f"/api/v1/admin/verifications/certificates/{cert_id}/review",
        headers=admin_headers,
        json={"decision": "verified", "remarks": "Verified issuer record"},
    )
    assert rev_cert.status_code == 200, rev_cert.text
    assert rev_cert.json()["verification_status"] == "verified"

    rev_proj = client.post(
        f"/api/v1/admin/verifications/projects/{ev_id}/review",
        headers=admin_headers,
        json={"decision": "approved", "remarks": "Clean repo code"},
    )
    assert rev_proj.status_code == 200, rev_proj.text
    assert rev_proj.json()["status"] == "approved"
    assert rev_proj.json()["credential_code"].startswith("C360-PROJ-")

    # Public QR SVG & verify endpoint now confirm authentic!
    pub_after = client.get(f"/api/v1/credentials/verify/{cred_code}")
    assert pub_after.status_code == 200
    assert pub_after.json()["is_authentic"] is True
    assert pub_after.json()["status"] == "verified"

    qr_resp = client.get(f"/api/v1/credentials/verify/{cred_code}/qr.svg")
    assert qr_resp.status_code == 200
    assert "image/svg+xml" in qr_resp.headers["content-type"]

    # Admin revokes certificate -> public verify immediately reports revoked & not authentic
    revoke_res = client.post(
        f"/api/v1/credentials/{cred_id}/review",
        headers=admin_headers,
        json={"status": "revoked", "remarks": "Superseded certificate"},
    )
    assert revoke_res.status_code == 200
    pub_revoked = client.get(f"/api/v1/credentials/verify/{cred_code}")
    assert pub_revoked.json()["status"] == "revoked"
    assert pub_revoked.json()["is_authentic"] is False

    # Readiness history recorded snapshots across transitions & CSV export works
    hist = client.get("/api/v1/career-intelligence/history", headers=student_headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 2

    csv_export = client.get(
        "/api/v1/admin/reports/export?report_type=credentials&format=csv",
        headers=admin_headers,
    )
    assert csv_export.status_code == 200
    assert cred_code in csv_export.text

    # Student blocked from admin endpoints
    assert client.get("/api/v1/admin/overview", headers=student_headers).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=admin_headers).status_code == 200

    # Admin students list, mentors list, campus analytics, and student/readiness exports (regression check for college field)
    studs = client.get("/api/v1/admin/students", headers=admin_headers)
    assert studs.status_code == 200, studs.text
    assert "hashed_password" not in studs.text
    assert client.get("/api/v1/admin/mentors", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/admin/moderation/reports", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/admin/analytics/campus", headers=admin_headers).status_code == 200
    stud_csv = client.get("/api/v1/admin/reports/export?report_type=students&format=csv", headers=admin_headers)
    assert stud_csv.status_code == 200, stud_csv.text
    readiness_json = client.get("/api/v1/admin/reports/export?report_type=readiness&format=json", headers=admin_headers)
    assert readiness_json.status_code == 200, readiness_json.text

    # Admin can configure achievement definition cleanly and clean up afterwards
    ach_slug = f"custom-ach-{uuid4().hex[:6]}"
    ach_create = client.post(
        "/api/v1/admin/achievements",
        headers=admin_headers,
        json={
            "slug": ach_slug,
            "name": "Custom Readiness Milestone",
            "description": "Completed custom milestone",
            "criteria_type": "projects_verified",
            "criteria_threshold": 1,
            "points": 25,
        },
    )
    assert ach_create.status_code == 201
    created_ach = db_session.query(AchievementDefinition).filter_by(slug=ach_slug).first()
    if created_ach:
        db_session.delete(created_ach)
        db_session.commit()
