from tests.conftest import unique_email


def _setup_student(client, cleanup_users, prefix: str):
    email = unique_email(prefix)
    cleanup_users.append(email)
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"{prefix.title()} Student",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "college": "NIT Trichy",
            "degree": "B.Tech",
            "department": "ECE",
            "academic_year": 3,
            "semester": 5,
            "target_career_slug": "embedded-systems-engineer",
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200
    return headers


def test_roadmap_generation_lock_enforcement_completion_and_isolation(client, cleanup_users):
    headers_a = _setup_student(client, cleanup_users, "roadmap_a")
    headers_b = _setup_student(client, cleanup_users, "roadmap_b")

    # Claim high C & Embedded C so completing a foundation task raises effective level 1 -> 2
    client.put(
        "/api/v1/skills",
        headers=headers_a,
        json={
            "claims": [
                {"skill_slug": "c-programming", "claimed_level": 4},
                {"skill_slug": "embedded-c", "claimed_level": 2},
            ]
        },
    )

    gen = client.post("/api/v1/roadmap/generate", headers=headers_a)
    assert gen.status_code == 200
    roadmap = gen.json()
    assert len(roadmap["stages"]) >= 2
    assert roadmap["stages"][0]["depth"] == 0

    all_tasks = [t for st in roadmap["stages"] for t in st["tasks"]]
    can_task = next(t for t in all_tasks if t["skill_slug"] == "can-bus")
    assert can_task["is_locked"] is True

    # Locked skill cannot be completed prematurely
    locked_res = client.post(
        f"/api/v1/roadmap/tasks/{can_task['id']}/complete",
        headers=headers_a,
    )
    assert locked_res.status_code == 409

    # Cross-user isolation: User B cannot complete User A's unlocked task
    c_task = next(t for t in all_tasks if t["skill_slug"] == "c-programming")
    assert c_task["is_locked"] is False
    cross_res = client.post(
        f"/api/v1/roadmap/tasks/{c_task['id']}/complete",
        headers=headers_b,
    )
    assert cross_res.status_code == 404

    # Completing C task recalculates readiness, unlocks embedded-c, and records progress history
    complete_res = client.post(
        f"/api/v1/roadmap/tasks/{c_task['id']}/complete",
        headers=headers_a,
    )
    assert complete_res.status_code == 200
    payload = complete_res.json()
    assert payload["task"]["is_completed"] is True
    assert payload["diff"]["evidenced_after"] > payload["diff"]["evidenced_before"]
    assert "embedded-c" in payload["diff"]["newly_unlocked_skills"]

    hist_res = client.get("/api/v1/progress", headers=headers_a)
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert len(history) >= 2
    assert history[-1]["event_type"] == "roadmap_task_completed"
