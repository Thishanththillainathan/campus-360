from app.models.user import User
from tests.conftest import unique_email


def test_m17_projects_lab_submission_faculty_review_and_m18_placement(
    client, db_session, cleanup_users
):
    stu_email = unique_email("m17_stu")
    fac_email = unique_email("m17_fac")
    cleanup_users.extend([stu_email, fac_email])

    stu_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Design Student", "email": stu_email, "password": "StrongPassword123!"},
    )
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}
    client.put(
        "/api/v1/profile",
        headers=stu_headers,
        json={
            "college": "NID",
            "degree": "B.Des",
            "department": "UX/UI Design",
            "target_career_slug": "ux-ui-designer",
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )

    # Browse projects & submit UX portfolio project
    projects = client.get("/api/v1/projects?project_type=design_portfolio").json()
    assert len(projects) >= 1
    proj_id = projects[0]["id"]

    sub = client.post(
        "/api/v1/projects/submissions",
        headers=stu_headers,
        json={
            "project_id": proj_id,
            "artifact_url": "https://figma.com/file/sample-campus-redesign",
            "summary_text": "Conducted 3 moderated usability tests and implemented WCAG AA focus rings.",
        },
    )
    assert sub.status_code == 201
    sub_id = sub.json()["id"]
    assert sub.json()["status"] == "submitted"

    # Verified portfolio is empty before review
    assert client.get("/api/v1/projects/submissions?verified_only=true", headers=stu_headers).json() == []

    # Faculty verifies submission
    fac_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Design Mentor", "email": fac_email, "password": "StrongPassword123!"},
    )
    fac_user = db_session.query(User).filter(User.email == fac_email).first()
    fac_user.role = "faculty"
    db_session.commit()
    fac_headers = {"Authorization": f"Bearer {fac_reg.json()['access_token']}"}

    rev = client.post(
        f"/api/v1/projects/submissions/{sub_id}/review",
        headers=fac_headers,
        json={"score_percent": 90.0, "feedback": "Strong usability synthesis.", "verified": True},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "verified"

    # M18 Resume now includes verified project
    resume = client.get("/api/v1/placement/resume", headers=stu_headers).json()
    assert len(resume["verified_projects"]) == 1

    # M18 JD match + Interview prompts + Application tracker
    jd = client.post(
        "/api/v1/placement/jd-match",
        headers=stu_headers,
        json={
            "job_description": "Seeking UX/UI Product Designer skilled in user research, wireframing, HTML/CSS, and usability testing."
        },
    )
    assert jd.status_code == 200
    assert "disclaimer" in jd.json()

    prompts = client.get("/api/v1/placement/interview-prompts?domain_slug=architecture-design").json()
    assert len(prompts) >= 1

    app_create = client.post(
        "/api/v1/placement/applications",
        headers=stu_headers,
        json={"company_name": "Zoho Design", "role_title": "UX Intern", "status": "applied"},
    )
    assert app_create.status_code == 201
    app_id = app_create.json()["id"]
    assert (
        client.patch(
            f"/api/v1/placement/applications/{app_id}",
            headers=stu_headers,
            json={"status": "interviewing"},
        ).status_code
        == 200
    )
