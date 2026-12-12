import pytest

from tests.conftest import unique_email

EIGHT_PERSONAS = [
    ("engineering-technology", "electrical-electronics-engineering", "embedded-systems-engineer", "c-programming", [1, 1, 1]),
    ("engineering-technology", "computer-science", "full-stack-web-developer", "javascript-es6", [1, 1]),
    ("commerce-finance", "finance", "financial-analyst", "financial-accounting", [1, 1]),
    ("arts-humanities", "psychology", "behavioral-counseling-analyst", "quantitative-research", [0, 0]),
    ("engineering-technology", "mechanical-engineering", "manufacturing-engineer", "cad-cam-gdt", [0, 0]),
    ("medicine-healthcare", "nursing", "clinical-public-health-nurse", "clinical-patient-safety", [1, 1]),
    ("law", "corporate-law", "corporate-legal-research-associate", "statutory-legal-research", [1, 0]),
    ("architecture-design", "ux-ui-design", "ux-ui-designer", "user-research-usability", [1, 1]),
]


@pytest.mark.parametrize(
    "domain_slug,discipline_slug,career_slug,quiz_skill,quiz_answers",
    EIGHT_PERSONAS,
)
def test_m25_eight_cross_disciplinary_end_to_end_journeys(
    client,
    cleanup_users,
    domain_slug,
    discipline_slug,
    career_slug,
    quiz_skill,
    quiz_answers,
):
    email = unique_email(f"m25_{career_slug[:8]}")
    cleanup_users.append(email)

    # 1. Register
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"Persona {career_slug}",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. Taxonomy onboarding
    tree = client.get(f"/api/v1/taxonomy/tree?domain_slug={domain_slug}").json()
    dom = tree[0]
    disc = next(d for d in dom["disciplines"] if d["slug"] == discipline_slug)
    prof = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "college": "National Campus",
            "pathway_type": "academic",
            "domain_id": dom["id"],
            "discipline_id": disc["id"],
            "qualification_id": disc["qualifications"][0]["id"],
            "department_id": disc["departments"][0]["id"],
            "target_career_slug": career_slug,
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200

    # 3. Assessment + Quiz + Project Evidence
    assert (
        client.put(
            "/api/v1/skills",
            headers=headers,
            json={"claims": [{"skill_slug": quiz_skill, "claimed_level": 4}]},
        ).status_code
        == 200
    )
    quiz_res = client.post(
        f"/api/v1/quiz/{quiz_skill}/submit",
        headers=headers,
        json={"answers": quiz_answers},
    )
    assert quiz_res.status_code == 200
    assert quiz_res.json()["attempt"]["passed"] is True

    ev_res = client.post(
        "/api/v1/skills/evidence",
        headers=headers,
        json={
            "skill_slug": quiz_skill,
            "title": f"Verified {career_slug} portfolio piece",
            "url": f"https://github.com/campus360-demo/{career_slug}",
        },
    )
    assert ev_res.status_code == 201

    # 4. Gap Analysis + Roadmap + Task Completion + Analytics
    gap = client.get("/api/v1/analysis", headers=headers)
    assert gap.status_code == 200
    assert gap.json()["evidenced_coverage"] > 0

    roadmap = client.post("/api/v1/roadmap/generate", headers=headers).json()
    unlocked = next(
        t for st in roadmap["stages"] for t in st["tasks"] if not t["is_locked"]
    )
    comp = client.post(
        f"/api/v1/roadmap/tasks/{unlocked['id']}/complete",
        headers=headers,
    )
    assert comp.status_code == 200

    analytics = client.get("/api/v1/analytics/student", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["quiz_attempts"] >= 1
