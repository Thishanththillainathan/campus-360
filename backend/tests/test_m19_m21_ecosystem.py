from app.models.user import User
from tests.conftest import unique_email


def test_m19_mentor_consent_gating_and_audit(client, db_session, cleanup_users):
    stu_email = unique_email("m19_stu")
    men_email = unique_email("m19_men")
    cleanup_users.extend([stu_email, men_email])

    stu_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Student S", "email": stu_email, "password": "StrongPassword123!"},
    )
    stu_id = stu_reg.json()["user"]["id"]
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}
    client.put(
        "/api/v1/profile",
        headers=stu_headers,
        json={"target_career_slug": "embedded-systems-engineer", "weekly_hours": 10, "onboarding_completed": True},
    )

    men_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Mentor M", "email": men_email, "password": "StrongPassword123!"},
    )
    men_id = men_reg.json()["user"]["id"]
    men_user = db_session.query(User).filter(User.email == men_email).first()
    men_user.role = "mentor"
    db_session.commit()
    men_headers = {"Authorization": f"Bearer {men_reg.json()['access_token']}"}

    # Mentor creates profile
    assert (
        client.put(
            "/api/v1/mentors/profile",
            headers=men_headers,
            json={
                "headline": "Senior Firmware Architect",
                "expertise_domains": ["engineering-technology"],
                "disciplines": ["ECE"],
            },
        ).status_code
        == 200
    )

    # Without consent/active relationship, mentor is blocked (403)
    assert client.get(f"/api/v1/mentors/students/{stu_id}/progress", headers=men_headers).status_code == 403

    # Student requests mentorship with consent, mentor accepts -> access granted
    req = client.post(
        "/api/v1/mentors/requests",
        headers=stu_headers,
        json={"mentor_user_id": men_id, "consent_granted": True},
    )
    assert req.status_code == 201
    rel_id = req.json()["id"]

    assert (
        client.post(
            f"/api/v1/mentors/relationships/{rel_id}/respond",
            headers=men_headers,
            json={"decision": "active"},
        ).status_code
        == 200
    )
    prog = client.get(f"/api/v1/mentors/students/{stu_id}/progress", headers=men_headers)
    assert prog.status_code == 200
    assert prog.json()["student_name"] == "Student S"

    # Student revokes consent -> mentor immediately blocked (403)
    assert (
        client.post(
            f"/api/v1/mentors/relationships/{rel_id}/consent",
            headers=stu_headers,
            json={"consent_granted": False},
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/mentors/students/{stu_id}/progress", headers=men_headers).status_code == 403


def test_m20_community_privacy_moderation_and_m21_global_pathways(
    client, db_session, cleanup_users
):
    stu_email = unique_email("m20_stu")
    mod_email = unique_email("m20_mod")
    cleanup_users.extend([stu_email, mod_email])

    stu_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Community Student", "email": stu_email, "password": "StrongPassword123!"},
    )
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}

    groups = client.get("/api/v1/community/groups", headers=stu_headers).json()
    assert len(groups) >= 3
    gid = groups[0]["id"]

    post = client.post(
        f"/api/v1/community/groups/{gid}/posts",
        headers=stu_headers,
        json={"title": "UART Ring Buffer Tips", "body": "Keep ISR logic minimal and static."},
    )
    assert post.status_code == 201
    post_data = post.json()
    assert "email" not in post_data
    assert stu_email not in str(post_data)

    # Report and moderate post
    rep = client.post(
        "/api/v1/community/reports",
        headers=stu_headers,
        json={"target_type": "post", "target_id": post_data["id"], "reason": "Off-topic test report"},
    )
    assert rep.status_code == 201

    mod_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Faculty Moderator", "email": mod_email, "password": "StrongPassword123!"},
    )
    mod_user = db_session.query(User).filter(User.email == mod_email).first()
    mod_user.role = "faculty"
    db_session.commit()
    mod_headers = {"Authorization": f"Bearer {mod_reg.json()['access_token']}"}

    res = client.post(
        f"/api/v1/community/moderation/{rep.json()['id']}/resolve",
        headers=mod_headers,
        json={"action": "resolved_hidden"},
    )
    assert res.status_code == 200
    assert client.get(f"/api/v1/community/groups/{gid}/posts", headers=stu_headers).json() == []

    # M21 global pathways
    gp = client.get("/api/v1/global-pathways?country_code=UK").json()
    assert len(gp) >= 1
    assert all(item["source_url"].startswith("https://") for item in gp)
    assert any("NMC" in item["disclaimer"] for item in gp)
