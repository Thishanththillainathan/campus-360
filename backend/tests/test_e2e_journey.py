from datetime import date

from tests.conftest import unique_email


def test_full_end_to_end_student_journey_and_security_headers(client, cleanup_users):
    email = unique_email("e2e_aarav")
    cleanup_users.append(email)

    # 1. Security headers present on /health
    health = client.get("/health")
    assert health.status_code == 200
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"

    # 2. Register + Login + /auth/me + Onboarding
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarav E2E",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    assert (
        client.put(
            "/api/v1/profile",
            headers=headers,
            json={
                "college": "NIT Trichy",
                "degree": "B.Tech",
                "department": "ECE",
                "academic_year": 3,
                "semester": 5,
                "target_career_slug": "embedded-systems-engineer",
                "weekly_hours": 12,
                "onboarding_completed": True,
            },
        ).status_code
        == 200
    )

    # 3. Assessment + Gap Analysis
    assert (
        client.put(
            "/api/v1/skills",
            headers=headers,
            json={
                "claims": [
                    {"skill_slug": "c-programming", "claimed_level": 4},
                    {"skill_slug": "digital-electronics", "claimed_level": 3},
                    {"skill_slug": "embedded-c", "claimed_level": 2},
                ]
            },
        ).status_code
        == 200
    )
    gap_1 = client.get("/api/v1/analysis", headers=headers).json()
    assert gap_1["claimed_coverage"] > gap_1["evidenced_coverage"]

    # 4. Quiz + Project Evidence
    assert (
        client.post(
            "/api/v1/quiz/c-programming/submit",
            headers=headers,
            json={"answers": [1, 1, 1]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/skills/evidence",
            headers=headers,
            json={
                "skill_slug": "c-programming",
                "title": "Circular FIFO",
                "url": "https://github.com/aarav/fifo",
            },
        ).status_code
        == 201
    )

    # 5. Roadmap generation + task completion + recalculation
    roadmap = client.post("/api/v1/roadmap/generate", headers=headers).json()
    dig_task = next(
        t
        for st in roadmap["stages"]
        for t in st["tasks"]
        if t["skill_slug"] == "digital-electronics" and not t["is_locked"]
    )
    comp = client.post(
        f"/api/v1/roadmap/tasks/{dig_task['id']}/complete",
        headers=headers,
    )
    assert comp.status_code == 200
    assert comp.json()["diff"]["evidenced_after"] > comp.json()["diff"]["evidenced_before"]

    # 6. Progress History + Planner linked task
    history = client.get("/api/v1/progress", headers=headers).json()
    assert len(history) >= 4

    plan_res = client.post(
        "/api/v1/planner",
        headers=headers,
        json={
            "title": "Review Embedded C registers",
            "due_date": date.today().isoformat(),
            "priority": "high",
            "roadmap_task_id": dig_task["id"],
        },
    )
    assert plan_res.status_code == 201

    # 7. Logout revokes token
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
