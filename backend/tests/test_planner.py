from datetime import date, timedelta

from tests.conftest import unique_email


def _setup_user_with_roadmap(client, cleanup_users, prefix: str):
    email = unique_email(prefix)
    cleanup_users.append(email)
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"{prefix.title()} User",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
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
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )
    roadmap = client.post("/api/v1/roadmap/generate", headers=headers).json()
    first_task = roadmap["stages"][0]["tasks"][0]
    return headers, first_task


def test_planner_crud_roadmap_linkage_and_isolation(client, cleanup_users):
    headers_a, rt_a = _setup_user_with_roadmap(client, cleanup_users, "plan_a")
    headers_b, _ = _setup_user_with_roadmap(client, cleanup_users, "plan_b")

    today = date.today()
    tomorrow = today + timedelta(days=1)

    # Create planner task linked to A's roadmap task
    create_res = client.post(
        "/api/v1/planner",
        headers=headers_a,
        json={
            "title": "Finish C Ring Buffer lab",
            "notes": "Focus on static circular queue",
            "due_date": tomorrow.isoformat(),
            "priority": "high",
            "status": "todo",
            "roadmap_task_id": rt_a["id"],
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["roadmap_task_id"] == rt_a["id"]
    assert created["roadmap_task_title"] == rt_a["title"]
    assert created["priority"] == "high"

    # User B cannot link to A's roadmap task
    bad_link = client.post(
        "/api/v1/planner",
        headers=headers_b,
        json={
            "title": "Attempt cross-user link",
            "roadmap_task_id": rt_a["id"],
        },
    )
    assert bad_link.status_code == 404

    # User A lists and updates status/due_date
    list_a = client.get("/api/v1/planner", headers=headers_a)
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1

    patch_a = client.patch(
        f"/api/v1/planner/{created['id']}",
        headers=headers_a,
        json={"status": "done", "due_date": today.isoformat()},
    )
    assert patch_a.status_code == 200
    assert patch_a.json()["status"] == "done"

    # User B cannot update or delete A's task
    assert (
        client.patch(
            f"/api/v1/planner/{created['id']}",
            headers=headers_b,
            json={"status": "in_progress"},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/planner/{created['id']}", headers=headers_b).status_code
        == 404
    )

    # User A deletes cleanly
    del_a = client.delete(f"/api/v1/planner/{created['id']}", headers=headers_a)
    assert del_a.status_code == 200
    assert client.get("/api/v1/planner", headers=headers_a).json() == []
