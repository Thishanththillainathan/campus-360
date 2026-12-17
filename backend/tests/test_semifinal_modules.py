from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from app.models.user import User
from app.services.achievement_service import award_points, update_streak
from tests.conftest import unique_email


def _register_and_onboard(
    client, db_session, cleanup_users: list[str], prefix: str, role: str = "student"
) -> tuple[str, dict[str, str]]:
    email = unique_email(prefix)
    cleanup_users.append(email)
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"{prefix.replace('_', ' ').title()}",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    user_id = res.json()["user"]["id"]
    if role != "student":
        u = db_session.query(User).filter(User.email == email).first()
        u.role = role
        db_session.commit()
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
    prof = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "college": "NIT Trichy",
            "degree": "B.Tech",
            "department": "CSE",
            "academic_year": 3,
            "semester": 5,
            "target_career_slug": "full-stack-web-developer",
            "weekly_hours": 12,
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200
    return user_id, headers


def test_unit_streak_and_idempotent_points(client, db_session, cleanup_users):
    uid, _ = _register_and_onboard(client, db_session, cleanup_users, "unit_streak")
    from uuid import UUID

    user_uuid = UUID(uid)
    day1 = date(2026, 12, 10)
    day2 = date(2026, 12, 11)
    day4 = date(2026, 12, 13)

    s1 = update_streak(db_session, user_id=user_uuid, activity_date=day1)
    assert s1.current_streak == 1
    assert s1.longest_streak == 1

    # Same day activity is idempotent
    s_same = update_streak(db_session, user_id=user_uuid, activity_date=day1)
    assert s_same.current_streak == 1

    # Consecutive day increments streak
    s2 = update_streak(db_session, user_id=user_uuid, activity_date=day2)
    assert s2.current_streak == 2
    assert s2.longest_streak == 2

    # Gap resets current streak but preserves longest_streak
    s3 = update_streak(db_session, user_id=user_uuid, activity_date=day4)
    assert s3.current_streak == 1
    assert s3.longest_streak == 2

    # Idempotent points prevent duplicate transactions
    ok1 = award_points(
        db_session,
        user_id=user_uuid,
        points=50,
        reason="Test unit reward",
        idempotency_key=f"unit:{uid}:1",
    )
    ok2 = award_points(
        db_session,
        user_id=user_uuid,
        points=50,
        reason="Test unit reward duplicate",
        idempotency_key=f"unit:{uid}:1",
    )
    db_session.commit()
    assert ok1 is True
    assert ok2 is False


def test_module_01_passport_privacy_certificates_and_ownership(client, db_session, cleanup_users):
    _, h_a = _register_and_onboard(client, db_session, cleanup_users, "pass_a")
    _, h_b = _register_and_onboard(client, db_session, cleanup_users, "pass_b")

    me_a = client.get("/api/v1/passport/me", headers=h_a)
    assert me_a.status_code == 200
    slug_a = me_a.json()["slug"]
    assert me_a.json()["visibility"] == "private"

    # Private passport is hidden from public access
    assert client.get(f"/api/v1/passport/{slug_a}").status_code == 404

    # Make public with custom slug
    custom_slug = f"aarav-pass-{uuid4().hex[:6]}"
    upd = client.patch(
        "/api/v1/passport/me",
        headers=h_a,
        json={"slug": custom_slug, "visibility": "public", "headline": "Systems & Web Builder"},
    )
    assert upd.status_code == 200
    assert upd.json()["visibility"] == "public"

    # Public passport accessible without auth and never exposes email
    pub = client.get(f"/api/v1/passport/{custom_slug}")
    assert pub.status_code == 200
    pub_json = pub.json()
    assert pub_json["headline"] == "Systems & Web Builder"
    assert "email" not in pub_json

    # User B cannot claim User A's slug (409)
    assert (
        client.patch(
            "/api/v1/passport/me", headers=h_b, json={"slug": custom_slug}
        ).status_code
        == 409
    )

    # Certificates & ownership isolation
    cert = client.post(
        "/api/v1/passport/me/certificates",
        headers=h_a,
        json={
            "title": "NPTEL Embedded Systems",
            "issuer": "IIT Madras",
            "issue_date": "2026-10-01",
            "file_url": "https://nptel.ac.in/cert/123",
        },
    )
    assert cert.status_code == 201
    cert_id = cert.json()["id"]

    # User B cannot delete A's certificate
    assert (
        client.delete(f"/api/v1/passport/me/certificates/{cert_id}", headers=h_b).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/passport/me/certificates/{cert_id}", headers=h_a).status_code
        == 200
    )


def test_module_02_opportunities_admin_bookmarks_and_applications(client, db_session, cleanup_users):
    _, h_stu = _register_and_onboard(client, db_session, cleanup_users, "opp_stu")
    _, h_other = _register_and_onboard(client, db_session, cleanup_users, "opp_other")
    _, h_adm = _register_and_onboard(client, db_session, cleanup_users, "opp_adm", role="admin")

    # Student cannot create opportunity
    forbidden = client.post(
        "/api/v1/opportunities",
        headers=h_stu,
        json={
            "title": "Unauthorized Opp",
            "type": "hackathon",
            "organizer": "Test",
            "description": "Should be rejected for student role.",
            "application_url": "https://example.com",
        },
    )
    assert forbidden.status_code == 403

    # Admin creates opportunity
    created = client.post(
        "/api/v1/opportunities",
        headers=h_adm,
        json={
            "title": "Rack It Up 2026 Finals Grant",
            "type": "hackathon",
            "organizer": "Campus Tech",
            "description": "National finalist engineering innovation showcase.",
            "eligibility": "Top 10 semifinalists",
            "location": "Bengaluru",
            "application_url": "https://example.com/rackitup",
            "deadline": (date.today() + timedelta(days=14)).isoformat(),
        },
    )
    assert created.status_code == 201
    opp_id = created.json()["id"]

    # Filter & search
    search_res = client.get("/api/v1/opportunities?q=Rack+It+Up&type=hackathon", headers=h_stu)
    assert search_res.status_code == 200
    assert any(o["id"] == opp_id for o in search_res.json())

    # Bookmark & apply
    assert client.post(f"/api/v1/opportunities/{opp_id}/bookmark", headers=h_stu).status_code == 201
    assert any(o["id"] == opp_id for o in client.get("/api/v1/opportunities/bookmarks", headers=h_stu).json())

    app_res = client.post(
        f"/api/v1/opportunities/{opp_id}/apply",
        headers=h_stu,
        json={"status": "APPLIED", "notes": "Submitted pitch deck"},
    )
    assert app_res.status_code == 201
    app_id = app_res.json()["id"]

    # Other student cannot modify application
    assert (
        client.patch(
            f"/api/v1/opportunities/applications/{app_id}",
            headers=h_other,
            json={"status": "SELECTED"},
        ).status_code
        == 404
    )
    upd_app = client.patch(
        f"/api/v1/opportunities/applications/{app_id}",
        headers=h_stu,
        json={"status": "SHORTLISTED"},
    )
    assert upd_app.status_code == 200
    assert upd_app.json()["status"] == "SHORTLISTED"

    # Clean up test-created opportunity (created_by uses ON DELETE SET NULL)
    assert client.delete(f"/api/v1/opportunities/{opp_id}", headers=h_adm).status_code == 200
    from app.models.opportunities import Opportunity
    from uuid import UUID

    opp_row = db_session.query(Opportunity).filter(Opportunity.id == UUID(opp_id)).first()
    if opp_row is not None:
        db_session.delete(opp_row)
        db_session.commit()


def test_module_03_project_skill_mapper_and_evidence_verification(client, db_session, cleanup_users):
    _, h_stu = _register_and_onboard(client, db_session, cleanup_users, "proj_stu")
    _, h_fac = _register_and_onboard(client, db_session, cleanup_users, "proj_fac", role="faculty")

    # Baseline evidenced coverage before adding project
    gap_before = client.get("/api/v1/analysis", headers=h_stu).json()["evidenced_coverage"]

    proj = client.post(
        "/api/v1/projects",
        headers=h_stu,
        json={
            "title": "FastAPI Campus Portal",
            "description": "Implemented REST APIs and React UI with PostgreSQL.",
            "category": "software",
            "technologies": ["React", "FastAPI", "PostgreSQL"],
            "github_url": "https://github.com/example/campus-portal",
            "skill_slugs": ["react-frontend", "backend-fastapi-node"],
        },
    )
    assert proj.status_code == 201
    proj_id = proj.json()["id"]
    assert all(s["verification_state"] == "self_declared_pending" for s in proj.json()["skills"])

    # Adding project MUST NOT automatically verify skills or increase evidenced coverage
    gap_after_create = client.get("/api/v1/analysis", headers=h_stu).json()["evidenced_coverage"]
    assert gap_after_create == gap_before

    # Upload evidence (starts as pending)
    ev = client.post(
        f"/api/v1/projects/{proj_id}/evidence",
        headers=h_stu,
        json={
            "evidence_url": "https://github.com/example/campus-portal/actions",
            "evidence_type": "repository",
            "description": "CI test run and repository link",
        },
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]
    assert ev.json()["status"] == "pending"

    # Student cannot self-review
    assert (
        client.post(
            f"/api/v1/projects/evidence/{ev_id}/review",
            headers=h_stu,
            json={"status": "approved", "remarks": "Self approval attempt"},
        ).status_code
        == 403
    )

    # Faculty approves evidence -> promotes skill verification in project & passport
    rev = client.post(
        f"/api/v1/projects/evidence/{ev_id}/review",
        headers=h_fac,
        json={"status": "approved", "remarks": "Clean API ownership and passing tests."},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "approved"

    refreshed_proj = client.get(f"/api/v1/projects/{proj_id}", headers=h_stu).json()
    assert all(s["verification_state"] == "approved_project_evidence" for s in refreshed_proj["skills"])


def test_module_04_achievements_and_leaderboard_privacy(client, db_session, cleanup_users):
    uid_a, h_a = _register_and_onboard(client, db_session, cleanup_users, "ach_a")
    uid_b, h_b = _register_and_onboard(client, db_session, cleanup_users, "ach_b")

    # Student A completes a quiz -> earns points & First Assessment badge
    q_info = client.get("/api/v1/quiz/javascript-es6", headers=h_a).json()
    q_res = client.post(
        "/api/v1/quiz/javascript-es6/submit",
        headers=h_a,
        json={"answers": [0] * len(q_info["questions"])},
    )
    assert q_res.status_code == 200

    ach_a = client.get("/api/v1/achievements/me", headers=h_a).json()
    assert ach_a["total_points"] >= 50
    assert any(b["slug"] == "first-assessment" for b in ach_a["earned_achievements"])

    # Leaderboard includes Student A when opted in
    lb = client.get("/api/v1/leaderboard?limit=100", headers=h_b).json()
    assert any(e["user_id"] == uid_a for e in lb["entries"])
    assert all("email" not in str(e) for e in lb["entries"])

    # Student A opts out of leaderboard -> hidden immediately
    priv = client.patch(
        "/api/v1/achievements/me/privacy",
        headers=h_a,
        json={"leaderboard_opt_in": False},
    )
    assert priv.status_code == 200
    lb_after = client.get("/api/v1/leaderboard?limit=100", headers=h_b).json()
    assert all(e["user_id"] != uid_a for e in lb_after["entries"])
    assert uid_b  # keep lint clean


def test_module_05_placement_no_answer_leak_and_server_grading(client, db_session, cleanup_users):
    _, h_a = _register_and_onboard(client, db_session, cleanup_users, "place_a")
    _, h_b = _register_and_onboard(client, db_session, cleanup_users, "place_b")

    sets = client.get("/api/v1/placement/question-sets", headers=h_a).json()
    assert len(sets) >= 5
    set_id = sets[0]["id"]

    # Answers must NEVER leak before submission
    detail = client.get(f"/api/v1/placement/question-sets/{set_id}", headers=h_a).json()
    for q in detail["questions"]:
        assert "correct_answer" not in q
        assert "explanation" not in q

    # Start attempt & verify ownership
    att = client.post("/api/v1/placement/attempts", headers=h_a, json={"set_id": set_id}).json()
    att_id = att["id"]
    answers_payload = [{"question_id": q["id"], "answer": 1} for q in detail["questions"]]

    assert (
        client.post(
            f"/api/v1/placement/attempts/{att_id}/submit",
            headers=h_b,
            json={"answers": answers_payload},
        ).status_code
        == 404
    )

    sub = client.post(
        f"/api/v1/placement/attempts/{att_id}/submit",
        headers=h_a,
        json={"answers": answers_payload},
    )
    assert sub.status_code == 200
    assert sub.json()["score"] is not None
    assert len(sub.json()["feedback"]) == len(detail["questions"])

    # Cannot double-submit
    assert (
        client.post(
            f"/api/v1/placement/attempts/{att_id}/submit",
            headers=h_a,
            json={"answers": answers_payload},
        ).status_code
        == 409
    )

    # Interview, coding practice, companies, and analytics
    assert (
        client.post(
            "/api/v1/placement/coding-practice",
            headers=h_a,
            json={
                "platform": "LeetCode",
                "topic": "Graphs",
                "problem_title": "Course Schedule",
                "difficulty": "medium",
                "status": "solved",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/placement/interviews",
            headers=h_a,
            json={
                "company": "Zoho Corp",
                "role": "MTS",
                "interview_type": "technical",
                "outcome": "scheduled",
            },
        ).status_code
        == 201
    )
    analytics = client.get("/api/v1/placement/analytics/me", headers=h_a).json()
    assert analytics["total_tests_completed"] == 1
    assert analytics["coding_problems_solved"] == 1
    assert analytics["interviews_logged"] == 1


def test_module_06_07_08_planner_teams_and_peer_mentorship(client, db_session, cleanup_users):
    uid_a, h_a = _register_and_onboard(client, db_session, cleanup_users, "collab_a")
    uid_b, h_b = _register_and_onboard(client, db_session, cleanup_users, "collab_b")

    # Module 06: Events & Goals
    ev = client.post(
        "/api/v1/planner/events",
        headers=h_a,
        json={
            "title": "DBMS Lab Exam",
            "event_type": "exam",
            "start_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert ev.status_code == 201
    goal = client.post(
        "/api/v1/planner/goals",
        headers=h_a,
        json={"title": "Finish SQL Practice", "goal_period": "weekly", "progress": 50},
    )
    assert goal.status_code == 201
    goal_id = goal.json()["id"]
    assert client.patch(f"/api/v1/planner/goals/{goal_id}", headers=h_a, json={"progress": 100}).json()["status"] == "completed"
    assert client.get("/api/v1/planner/dashboard", headers=h_a).status_code == 200

    # Module 07: Teams
    team = client.post(
        "/api/v1/teams",
        headers=h_a,
        json={
            "name": "Campus Innovators",
            "description": "Building open-source campus tools with React and FastAPI.",
            "category": "software",
            "max_members": 3,
            "required_skill_slugs": ["react-frontend", "backend-fastapi-node"],
        },
    )
    assert team.status_code == 201
    team_id = team.json()["id"]

    # Non-member blocked from tasks
    assert client.get(f"/api/v1/teams/{team_id}/tasks", headers=h_b).status_code == 403

    # Student B requests to join
    jr = client.post(
        f"/api/v1/teams/{team_id}/join-requests",
        headers=h_b,
        json={"message": "I can build the React dashboard."},
    )
    assert jr.status_code == 201
    jr_id = jr.json()["id"]

    # Student B cannot approve own request
    assert (
        client.patch(
            f"/api/v1/teams/join-requests/{jr_id}",
            headers=h_b,
            json={"status": "approved"},
        ).status_code
        == 403
    )

    # Owner A approves B -> B gains workspace task access
    assert (
        client.patch(
            f"/api/v1/teams/join-requests/{jr_id}",
            headers=h_a,
            json={"status": "approved"},
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/teams/{team_id}/tasks", headers=h_b).status_code == 200
    assert (
        client.post(
            f"/api/v1/teams/{team_id}/tasks",
            headers=h_b,
            json={"title": "Design Skill Passport UI", "milestone": "M1"},
        ).status_code
        == 201
    )

    # Module 08: Peer Mentorship
    mp = client.post(
        "/api/v1/mentorship/profile",
        headers=h_a,
        json={
            "headline": "Backend & PostgreSQL Peer Mentor",
            "bio": "Helped 3 peers ship FastAPI backends.",
            "availability_note": "Sat 4-6 PM",
            "skill_slugs": ["backend-fastapi-node", "sql-modeling"],
        },
    )
    assert mp.status_code == 201

    mentors = client.get("/api/v1/mentorship/mentors?skill_slug=sql-modeling", headers=h_b).json()
    assert any(m["user_id"] == uid_a for m in mentors)

    mreq = client.post(
        "/api/v1/mentorship/requests",
        headers=h_b,
        json={
            "mentor_user_id": uid_a,
            "learning_objectives": "Learn Alembic migrations and SQL query indexing.",
            "consent_granted": True,
        },
    )
    assert mreq.status_code == 201
    mreq_id = mreq.json()["id"]

    # Mentee B cannot approve own request
    assert (
        client.patch(
            f"/api/v1/mentorship/requests/{mreq_id}",
            headers=h_b,
            json={"status": "active"},
        ).status_code
        == 403
    )
    # Mentor A approves
    assert (
        client.patch(
            f"/api/v1/mentorship/requests/{mreq_id}",
            headers=h_a,
            json={"status": "active"},
        ).status_code
        == 200
    )

    # Schedule session & submit feedback
    sess = client.post(
        "/api/v1/mentorship/sessions",
        headers=h_b,
        json={
            "request_id": mreq_id,
            "topic": "PostgreSQL B-tree Indexing",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
            "duration_minutes": 45,
        },
    )
    assert sess.status_code == 201
    sess_id = sess.json()["id"]
    assert (
        client.post(
            "/api/v1/mentorship/feedback",
            headers=h_b,
            json={"session_id": sess_id, "rating": 5, "comments": "Very clear walkthrough!"},
        ).status_code
        == 201
    )
    assert uid_b


def test_semifinal_19_step_e2e_student_journey(client, db_session, cleanup_users):
    """End-to-end 19-step semi-final student journey across two student accounts."""
    # 1. Student A & Student B register
    uid_a, h_a = _register_and_onboard(client, db_session, cleanup_users, "e2e19_a")
    uid_b, h_b = _register_and_onboard(client, db_session, cleanup_users, "e2e19_b")

    # 2. Student A opens Skill Passport
    assert client.get("/api/v1/passport/me", headers=h_a).status_code == 200

    # 3-4. Student A adds project & maps skills
    proj = client.post(
        "/api/v1/projects",
        headers=h_a,
        json={
            "title": "Campus Telemetry Dashboard",
            "description": "Full-stack React + FastAPI project for sensor monitoring.",
            "category": "software",
            "technologies": ["React", "TypeScript", "FastAPI"],
        },
    ).json()
    assert (
        client.post(
            f"/api/v1/projects/{proj['id']}/skills",
            headers=h_a,
            json={"skill_slugs": ["react-frontend", "backend-fastapi-node"]},
        ).status_code
        == 200
    )

    # 5. Student A attaches project evidence
    assert (
        client.post(
            f"/api/v1/projects/{proj['id']}/evidence",
            headers=h_a,
            json={
                "evidence_url": "https://github.com/student/campus-telemetry",
                "evidence_type": "repository",
            },
        ).status_code
        == 201
    )

    # 6-8. Student A discovers, bookmarks, and tracks an opportunity
    opps = client.get("/api/v1/opportunities", headers=h_a).json()
    assert len(opps) >= 1
    opp_id = opps[0]["id"]
    assert client.post(f"/api/v1/opportunities/{opp_id}/bookmark", headers=h_a).status_code == 201
    assert (
        client.post(
            f"/api/v1/opportunities/{opp_id}/apply",
            headers=h_a,
            json={"status": "APPLIED"},
        ).status_code
        == 201
    )

    # 9. Student A completes a placement practice test
    qsets = client.get("/api/v1/placement/question-sets", headers=h_a).json()
    qdetail = client.get(f"/api/v1/placement/question-sets/{qsets[0]['id']}", headers=h_a).json()
    att = client.post(
        "/api/v1/placement/attempts", headers=h_a, json={"set_id": qsets[0]["id"]}
    ).json()
    assert (
        client.post(
            f"/api/v1/placement/attempts/{att['id']}/submit",
            headers=h_a,
            json={"answers": [{"question_id": q["id"], "answer": 1} for q in qdetail["questions"]]},
        ).status_code
        == 200
    )

    # 10-12. Student A creates a learning task, completes a goal milestone, earns valid achievement
    assert (
        client.post(
            "/api/v1/planner/tasks",
            headers=h_a,
            json={"title": "Review SQL normalization", "priority": "high"},
        ).status_code
        == 201
    )
    goal = client.post(
        "/api/v1/planner/goals",
        headers=h_a,
        json={"title": "Finish Placement Mock Set", "goal_period": "weekly"},
    ).json()
    assert (
        client.patch(
            f"/api/v1/planner/goals/{goal['id']}", headers=h_a, json={"progress": 100}
        ).status_code
        == 200
    )
    ach_me = client.get("/api/v1/achievements/me", headers=h_a).json()
    earned_slugs = {b["slug"] for b in ach_me["earned_achievements"]}
    assert "first-project" in earned_slugs
    assert "milestone-starter" in earned_slugs
    assert "placement-challenger" in earned_slugs

    # 13-15. Student A creates a team, Student B requests to join, A approves
    team = client.post(
        "/api/v1/teams",
        headers=h_a,
        json={
            "name": "Rack It Up Builders",
            "description": "Collaborating on campus readiness features.",
            "category": "hackathon",
            "max_members": 4,
            "required_skill_slugs": ["react-frontend"],
        },
    ).json()
    jr = client.post(f"/api/v1/teams/{team['id']}/join-requests", headers=h_b).json()
    assert (
        client.patch(
            f"/api/v1/teams/join-requests/{jr['id']}", headers=h_a, json={"status": "approved"}
        ).status_code
        == 200
    )

    # 16-18. Student B sets up mentor profile, Student A discovers, requests, B approves
    assert (
        client.post(
            "/api/v1/mentorship/profile",
            headers=h_b,
            json={
                "headline": "Frontend Architecture Mentor",
                "skill_slugs": ["react-frontend"],
            },
        ).status_code
        == 201
    )
    found = client.get("/api/v1/mentorship/mentors?skill_slug=react-frontend", headers=h_a).json()
    assert any(m["user_id"] == uid_b for m in found)
    mr = client.post(
        "/api/v1/mentorship/requests",
        headers=h_a,
        json={"mentor_user_id": uid_b, "learning_objectives": "Improve React component testing."},
    ).json()
    assert (
        client.patch(
            f"/api/v1/mentorship/requests/{mr['id']}", headers=h_b, json={"status": "active"}
        ).status_code
        == 200
    )

    # 19. Ownership isolation verified between A & B
    assert client.get(f"/api/v1/projects/{proj['id']}", headers=h_b).status_code == 403
    assert uid_a
