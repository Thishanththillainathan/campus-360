"""Comprehensive backend + multi-actor E2E tests for Modules 9-16 Ecosystem Upgrade."""

from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from app.core.security import create_access_token, hash_password
from app.email.reminders import run_deadline_reminders
from app.models.campus_and_learning import CampusEvent
from app.models.ecosystem import CommunityGroup
from app.models.opportunities import Opportunity
from app.models.user import User


def _make_student(client, prefix: str, full_name: str, career: str = "embedded-systems-engineer") -> tuple[str, dict]:
    email = f"{prefix}_{uuid4().hex[:8]}@example.com"
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": full_name},
    )
    assert reg.status_code == 201, reg.text
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = client.put(
        "/api/v1/profile",
        headers=headers,
        json={"target_career_slug": career, "weekly_hours": 12},
    )
    assert prof.status_code == 200, prof.text
    return email, headers


def _make_admin(db_session, prefix: str) -> tuple[str, dict]:
    email = f"{prefix}_{uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        full_name="Campus Ecosystem Admin",
        hashed_password=hash_password("AdminPass123!"),
        role="super_admin",
        email_verified=True,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token, _, _ = create_access_token(str(user.id))
    return email, {"Authorization": f"Bearer {token}"}


def test_modules_11_12_13_14_15_full_ecosystem_journey(client, db_session, cleanup_users):
    s1_email, s1_headers = _make_student(client, "eco_s1", "Student One")
    s2_email, s2_headers = _make_student(client, "eco_s2", "Student Two")
    admin_email, admin_headers = _make_admin(db_session, "eco_admin")
    cleanup_users.extend([s1_email, s2_email, admin_email])

    # Track non-user-cascaded test records for cleanup
    created_opp_id = None
    created_event_id = None
    created_club_slug = None

    try:
        # --- MODULE 11: Opportunity Intelligence & Deadline Reminder Integration ---
        tomorrow = date.today() + timedelta(days=1)
        opp_res = client.post(
            "/api/v1/opportunities",
            headers=admin_headers,
            json={
                "title": f"Embedded Systems Challenge {uuid4().hex[:6]}",
                "type": "hackathon",
                "organizer": "Hardware Guild",
                "description": "Firmware build challenge",
                "eligibility": "Year 2-4 students",
                "location": "Online",
                "application_url": "https://example.org/apply-hw",
                "deadline": tomorrow.isoformat(),
            },
        )
        assert opp_res.status_code == 201, opp_res.text
        created_opp_id = opp_res.json()["id"]

        # Map required skill + set academic year constraint directly on Opportunity
        opp_obj = db_session.get(Opportunity, created_opp_id)
        opp_obj.min_academic_year = 2
        opp_obj.max_academic_year = 4
        db_session.commit()

        map_res = client.post(
            f"/api/v1/opportunity-intelligence/{created_opp_id}/skills",
            headers=admin_headers,
            json={"skill_slug": "c-programming", "required_level": 2, "is_mandatory": False},
        )
        assert map_res.status_code == 201, map_res.text

        # Before filling academic_year -> status MUST be missing_info (never fake eligible!)
        elig_missing = client.get(
            f"/api/v1/opportunity-intelligence/{created_opp_id}/eligibility",
            headers=s1_headers,
        )
        assert elig_missing.status_code == 200
        assert elig_missing.json()["eligibility_status"] == "missing_info"

        # Fill academic_year=3 in Skill Passport -> becomes eligible!
        client.patch(
            "/api/v1/passport/me",
            headers=s1_headers,
            json={"academic_year": 3, "department": "Electronics & Communication"},
        )
        elig_ok = client.get(
            f"/api/v1/opportunity-intelligence/{created_opp_id}/eligibility",
            headers=s1_headers,
        )
        assert elig_ok.status_code == 200
        assert elig_ok.json()["eligibility_status"] == "eligible"

        # Create readiness prep tasks in Planner + bookmark -> triggers email deadline reminder
        prep_res = client.post(
            f"/api/v1/opportunity-intelligence/{created_opp_id}/prep-tasks",
            headers=s1_headers,
        )
        assert prep_res.status_code == 201
        assert prep_res.json()["created_tasks"] >= 1

        bm_res = client.post(f"/api/v1/opportunities/{created_opp_id}/bookmark", headers=s1_headers)
        assert bm_res.status_code in (200, 201)
        sent_reminders = run_deadline_reminders(db_session)
        assert sent_reminders >= 1

        opp_analytics = client.get("/api/v1/opportunity-intelligence/analytics/me", headers=s1_headers)
        assert opp_analytics.status_code == 200
        assert opp_analytics.json()["bookmarked_count"] >= 1

        # --- MODULE 14: Advanced Learning Experience ---
        resources = client.get("/api/v1/learning/resources?skill_slug=c-programming", headers=s1_headers)
        assert resources.status_code == 200
        assert len(resources.json()) >= 1
        res_id = resources.json()[0]["id"]

        assert client.post(f"/api/v1/learning/resources/{res_id}/bookmark", headers=s1_headers).status_code == 201
        ms_res = client.post(
            "/api/v1/learning/milestones",
            headers=s1_headers,
            json={"skill_slug": "c-programming", "title": "Complete C Systems Foundations"},
        )
        assert ms_res.status_code == 201
        ms_id = ms_res.json()["id"]

        # Completing milestone BEFORE passing quiz must NOT issue a verified completion certificate!
        comp_unverified = client.patch(
            f"/api/v1/learning/milestones/{ms_id}",
            headers=s1_headers,
            json={"status": "completed"},
        )
        assert comp_unverified.status_code == 200
        assert comp_unverified.json()["verified_by_assessment"] is False
        assert comp_unverified.json()["credential_code"] is None

        # Pass quiz on c-programming -> re-completing milestone issues verified credential!
        quiz_data = client.get("/api/v1/quiz/c-programming", headers=s1_headers).json()
        # Use valid answers or look up correct indexes from DB for real pass
        from app.models.assessment import QuizQuestion
        from app.models.career import Skill

        sk_c = db_session.query(Skill).filter_by(slug="c-programming").first()
        qs = (
            db_session.query(QuizQuestion)
            .filter_by(skill_id=sk_c.id)
            .order_by(QuizQuestion.order_index.asc())
            .all()
        )
        q_submit = client.post(
            "/api/v1/quiz/c-programming/submit",
            headers=s1_headers,
            json={"answers": [q.correct_index for q in qs]},
        )
        assert q_submit.status_code == 200
        assert q_submit.json()["attempt"]["passed"] is True

        comp_verified = client.patch(
            f"/api/v1/learning/milestones/{ms_id}",
            headers=s1_headers,
            json={"status": "completed"},
        )
        assert comp_verified.status_code == 200
        assert comp_verified.json()["verified_by_assessment"] is True
        assert comp_verified.json()["credential_code"].startswith("C360-MILE-")

        lr_report = client.get("/api/v1/learning/progress-report", headers=s1_headers)
        assert lr_report.status_code == 200
        assert lr_report.json()["milestones_verified"] >= 1
        assert lr_report.json()["bookmarked_resources_count"] >= 1

        # --- MODULE 15: Advanced Placement Ecosystem ---
        # Update resume & test deterministic quality analyzer
        client.put(
            "/api/v1/placement/resume",
            headers=s1_headers,
            json={
                "headline": "Embedded Systems Developer & C Programmer",
                "summary": "Engineered STM32 RTOS telemetry pipelines reducing latency by 35% across 4 sensor nodes.",
                "education": [{"degree": "B.E. ECE", "year": "2027"}],
                "experience": [{"role": "Firmware Intern", "impact": "Built CAN driver reducing packet loss by 20%"}],
                "achievements": ["Top 10 Rack It Up 2026"],
            },
        )
        rq = client.get("/api/v1/placement/resume/quality", headers=s1_headers)
        assert rq.status_code == 200
        assert rq.json()["overall_score"] >= 70
        assert len(rq.json()["rules"]) == 6

        iv_exp = client.post(
            "/api/v1/placement/interview-experiences",
            headers=s1_headers,
            json={
                "company_name": "Bosch Mobility",
                "role": "Embedded Graduate Engineer",
                "difficulty": "medium",
                "outcome": "selected",
                "experience_summary": "Covered C pointers, volatile keyword, UART framing, and RTOS scheduling.",
                "tips": "Review bit manipulation and state machines.",
            },
        )
        assert iv_exp.status_code == 201
        assert len(client.get("/api/v1/placement/interview-experiences?company=Bosch", headers=s2_headers).json()) >= 1

        mock_iv = client.post(
            "/api/v1/placement/mock-interviews",
            headers=s1_headers,
            json={
                "interviewer_name": "Senior Mentor",
                "role_target": "Firmware Engineer",
                "company_target": "Qualcomm",
                "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            },
        )
        assert mock_iv.status_code == 201
        mock_id = mock_iv.json()["id"]
        assert client.patch(
            f"/api/v1/placement/mock-interviews/{mock_id}",
            headers=s1_headers,
            json={"status": "completed", "rating": 5, "feedback": "Strong register concepts"},
        ).status_code == 200

        # Student 2 cannot modify Student 1's mock interview!
        assert client.patch(
            f"/api/v1/placement/mock-interviews/{mock_id}",
            headers=s2_headers,
            json={"status": "cancelled"},
        ).status_code == 404

        comp_elig = client.get("/api/v1/placement/companies/eligibility", headers=s1_headers)
        assert comp_elig.status_code == 200
        assert len(comp_elig.json()) >= 1

        # --- MODULE 13: Campus Connect & Team Contributions ---
        # Student blocked from creating official campus events
        assert client.post(
            "/api/v1/campus/events",
            headers=s1_headers,
            json={
                "title": "Unauthorized Event",
                "event_date": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
            },
        ).status_code == 403

        ev_create = client.post(
            "/api/v1/campus/events",
            headers=admin_headers,
            json={
                "title": f"Campus Tech Expo {uuid4().hex[:6]}",
                "category": "expo",
                "event_date": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
                "capacity": 50,
            },
        )
        assert ev_create.status_code == 201
        created_event_id = ev_create.json()["id"]

        assert client.post(f"/api/v1/campus/events/{created_event_id}/register", headers=s1_headers).status_code == 201
        assert len(client.get("/api/v1/campus/events/my-history", headers=s1_headers).json()) == 1

        created_club_slug = f"robotics-club-{uuid4().hex[:6]}"
        club_res = client.post(
            "/api/v1/campus/clubs",
            headers=s1_headers,
            json={
                "slug": created_club_slug,
                "name": "Autonomous Robotics Club",
                "group_type": "club",
                "join_policy": "approval",
                "description": "Peer club building autonomous rovers and ROS nodes.",
            },
        )
        assert club_res.status_code == 201
        club_id = club_res.json()["id"]

        # Student 2 requests to join approval-gated club -> pending -> Student 1 approves!
        join_req = client.post(f"/api/v1/campus/clubs/{club_id}/join", headers=s2_headers)
        assert join_req.status_code == 201
        assert join_req.json()["status"] == "pending"
        mem_id = join_req.json()["membership_id"]

        assert client.post(
            f"/api/v1/campus/clubs/{club_id}/members/{mem_id}/review",
            headers=s2_headers,
            json={"decision": "active"},
        ).status_code == 403
        assert client.post(
            f"/api/v1/campus/clubs/{club_id}/members/{mem_id}/review",
            headers=s1_headers,
            json={"decision": "active"},
        ).json()["status"] == "active"

        # Team creation & contribution logging + non-member isolation
        team_res = client.post(
            "/api/v1/teams",
            headers=s1_headers,
            json={"name": "Firmware Squad", "description": "Real-time CAN stack", "max_members": 4},
        )
        assert team_res.status_code == 201
        team_id = team_res.json()["id"]
        assert client.post(
            f"/api/v1/campus/teams/{team_id}/contributions",
            headers=s1_headers,
            json={"summary": "Implemented CAN RX ring buffer", "hours_logged": 4.5, "milestone": "v1"},
        ).status_code == 201
        assert client.get(f"/api/v1/campus/teams/{team_id}/contributions", headers=s2_headers).status_code == 403

        # --- MODULE 12: Advanced Student Growth Analytics ---
        ga_weekly = client.get("/api/v1/growth-analytics/me?period=weekly", headers=s1_headers)
        assert ga_weekly.status_code == 200
        ga = ga_weekly.json()
        assert ga["summary"]["total_points"] > 0
        assert len(ga["assessment_trends"]) >= 1
        assert ga["goal_and_task_stats"]["tasks_total"] >= 1
        assert ga["placement_progress"]["mock_interviews_count"] == 1

        # Fresh Student 2 must have empty placement history (never fabricated!)
        ga_s2 = client.get("/api/v1/growth-analytics/me?period=monthly", headers=s2_headers).json()
        assert ga_s2["placement_progress"]["mock_tests_completed"] == 0
        assert ga_s2["assessment_trends"] == []

    finally:
        if created_opp_id:
            opp = db_session.get(Opportunity, created_opp_id)
            if opp:
                db_session.delete(opp)
        if created_event_id:
            ev = db_session.get(CampusEvent, created_event_id)
            if ev:
                db_session.delete(ev)
        if created_club_slug:
            grp = db_session.query(CommunityGroup).filter_by(slug=created_club_slug).first()
            if grp:
                db_session.delete(grp)
        db_session.commit()
