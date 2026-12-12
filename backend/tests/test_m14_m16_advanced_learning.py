from app.models.user import User
from tests.conftest import unique_email


def test_m14_configurable_assessments_provenance_and_instructor_verify(
    client, db_session, cleanup_users
):
    stu_email = unique_email("m14_stu")
    fac_email = unique_email("m14_fac")
    cleanup_users.extend([stu_email, fac_email])

    stu_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "BCom Student", "email": stu_email, "password": "StrongPassword123!"},
    )
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}
    client.put(
        "/api/v1/profile",
        headers=stu_headers,
        json={"target_career_slug": "financial-analyst", "weekly_hours": 10, "onboarding_completed": True},
    )
    client.put(
        "/api/v1/skills",
        headers=stu_headers,
        json={"claims": [{"skill_slug": "financial-accounting", "claimed_level": 4}]},
    )

    templates = client.get("/api/v1/assessments/templates?skill_slug=financial-accounting").json()
    assert len(templates) == 1
    tmpl = templates[0]
    assert tmpl["assessment_type"] == "case_study"

    # Submit self-rubric case study with accommodation
    sub = client.post(
        "/api/v1/assessments/submit",
        headers=stu_headers,
        json={
            "template_id": tmpl["id"],
            "response_text": "Reconciled operating cash flow against working capital delta.",
            "attachment_url": "https://github.com/student/three-statement-model",
            "self_check_scores": {
                "Accurate liquidity & solvency ratios": 40,
                "Working capital reconciliation": 40,
                "Clear executive notes & assumptions": 20,
            },
            "accommodations_applied": ["extra_time_allowed"],
        },
    )
    assert sub.status_code == 201
    sub_data = sub.json()
    assert sub_data["assessment_source"] == "self_rubric"
    assert sub_data["passed"] is False  # Self-rubric never masquerades as verified

    # Student cannot verify own submission
    assert (
        client.post(
            f"/api/v1/assessments/submissions/{sub_data['id']}/verify",
            headers=stu_headers,
            json={"score_percent": 95, "feedback": "Self approved"},
        ).status_code
        == 403
    )

    # Faculty verifies submission -> upgrades evidence
    fac_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Prof. Rao", "email": fac_email, "password": "StrongPassword123!"},
    )
    fac_user = db_session.query(User).filter(User.email == fac_email).first()
    fac_user.role = "faculty"
    db_session.commit()
    fac_headers = {"Authorization": f"Bearer {fac_reg.json()['access_token']}"}

    ver = client.post(
        f"/api/v1/assessments/submissions/{sub_data['id']}/verify",
        headers=fac_headers,
        json={"score_percent": 88.0, "feedback": "Accurate ratio analysis and clear assumptions."},
    )
    assert ver.status_code == 200
    assert ver.json()["assessment_source"] == "instructor_verified"
    assert ver.json()["passed"] is True
    assert ver.json()["status"] == "verified"


def test_m15_multi_career_goals_and_m16_personalized_schedule(client, cleanup_users):
    email = unique_email("m15_stu")
    cleanup_users.append(email)
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Multi Career", "email": email, "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    client.put(
        "/api/v1/profile",
        headers=headers,
        json={"target_career_slug": "data-analyst", "weekly_hours": 6, "onboarding_completed": True},
    )

    # Set 2 career goals
    put_goals = client.put(
        "/api/v1/goals",
        headers=headers,
        json={"career_slugs": ["data-analyst", "financial-analyst"]},
    )
    assert put_goals.status_code == 200
    assert len(put_goals.json()) == 2

    multi = client.get("/api/v1/analysis/multi-career", headers=headers)
    assert multi.status_code == 200
    multi_data = multi.json()
    assert len(multi_data["analyses"]) == 2
    shared_slugs = {s["skill_slug"] for s in multi_data["shared_competencies"]}
    assert "sql-modeling" in shared_slugs
    assert "descriptive-statistics" in shared_slugs

    # M16 preferences + personalized schedule + revision cycle
    pref_res = client.put(
        "/api/v1/learning/preferences",
        headers=headers,
        json={
            "preferred_modality": "hands_on",
            "session_length_minutes": 60,
            "study_days": ["Monday", "Wednesday", "Friday"],
            "revision_interval_days": 7,
        },
    )
    assert pref_res.status_code == 200

    sched = client.get("/api/v1/learning/schedule", headers=headers)
    assert sched.status_code == 200
    sched_data = sched.json()
    assert sched_data["weekly_hours"] == 6
    assert len(sched_data["sessions"]) >= 1
    assert sum(s["allocated_minutes"] for s in sched_data["sessions"]) <= 360

    rev = client.post("/api/v1/learning/revisions/sql-modeling/complete", headers=headers)
    assert rev.status_code == 200
    assert rev.json()["review_count"] == 1
