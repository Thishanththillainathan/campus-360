from tests.conftest import unique_email


def _register_and_onboard(client, cleanup_users, prefix: str):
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
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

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
            "weekly_hours": 12,
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200
    return headers


def test_assessment_quiz_evidence_gap_analysis_and_isolation(client, cleanup_users):
    headers_a = _register_and_onboard(client, cleanup_users, "aarav")
    headers_b = _register_and_onboard(client, cleanup_users, "meera")

    # 1. Aarav self-rates several skills high
    claim_res = client.put(
        "/api/v1/skills",
        headers=headers_a,
        json={
            "claims": [
                {"skill_slug": "c-programming", "claimed_level": 4},
                {"skill_slug": "digital-electronics", "claimed_level": 3},
                {"skill_slug": "embedded-c", "claimed_level": 3},
                {"skill_slug": "uart-spi-i2c", "claimed_level": 3},
            ]
        },
    )
    assert claim_res.status_code == 200

    # 2. Gap analysis shows claimed > evidenced and CAN Bus locked
    gap_before = client.get("/api/v1/analysis", headers=headers_a)
    assert gap_before.status_code == 200
    data_before = gap_before.json()
    assert data_before["claimed_coverage"] > data_before["evidenced_coverage"]
    by_slug = {s["skill_slug"]: s for s in data_before["skills"]}
    assert by_slug["c-programming"]["effective_level"] == 1
    assert by_slug["c-programming"]["confidence"] == 0.3
    assert by_slug["can-bus"]["is_locked"] is True
    assert "Embedded C" in by_slug["can-bus"]["lock_reason"]

    # 3. Quiz payload hides correct_index & explanation
    quiz_get = client.get("/api/v1/quiz/c-programming", headers=headers_a)
    assert quiz_get.status_code == 200
    quiz_data = quiz_get.json()
    assert len(quiz_data["questions"]) == 3
    for q in quiz_data["questions"]:
        assert "correct_index" not in q
        assert "explanation" not in q

    # 4. Submit passing answers (1, 1, 1 for c-programming)
    quiz_post = client.post(
        "/api/v1/quiz/c-programming/submit",
        headers=headers_a,
        json={"answers": [1, 1, 1]},
    )
    assert quiz_post.status_code == 200
    submit_data = quiz_post.json()
    assert submit_data["attempt"]["score_percent"] == 100.0
    assert submit_data["attempt"]["passed"] is True
    assert submit_data["diff"]["evidenced_after"] > submit_data["diff"]["evidenced_before"]
    assert "embedded-c" in submit_data["diff"]["newly_unlocked_skills"]

    # 5. Reject unsafe URL scheme, accept valid GitHub HTTPS URL
    bad_ev = client.post(
        "/api/v1/skills/evidence",
        headers=headers_a,
        json={
            "skill_slug": "c-programming",
            "title": "Bad URL",
            "url": "javascript:alert(1)",
        },
    )
    assert bad_ev.status_code == 422

    good_ev = client.post(
        "/api/v1/skills/evidence",
        headers=headers_a,
        json={
            "skill_slug": "c-programming",
            "title": "Ring Buffer C Library",
            "url": "https://github.com/aarav-ece/c-ring-buffer",
            "notes": "Zero-malloc ISR-safe ring buffer",
        },
    )
    assert good_ev.status_code == 201
    ev_id = good_ev.json()["evidence"]["id"]
    assert good_ev.json()["diff"]["evidenced_after"] > submit_data["diff"]["evidenced_after"]

    # 6. Verify confidence = 1.0 and effective = 4 on c-programming
    gap_after = client.get("/api/v1/analysis", headers=headers_a).json()
    c_eval = next(s for s in gap_after["skills"] if s["skill_slug"] == "c-programming")
    assert c_eval["confidence"] == 1.0
    assert c_eval["effective_level"] == 4
    assert c_eval["gap"] == 0

    # 7. Cross-user isolation: B sees 0 claimed/evidence and cannot delete A's evidence
    b_ev = client.get("/api/v1/skills/evidence", headers=headers_b)
    assert b_ev.status_code == 200
    assert b_ev.json() == []

    b_del = client.delete(f"/api/v1/skills/evidence/{ev_id}", headers=headers_b)
    assert b_del.status_code == 404
