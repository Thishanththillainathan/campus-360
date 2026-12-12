"""Domain-by-domain completeness verification and 10-domain student journeys."""

from uuid import uuid4

import pytest

from app.models.user import User
from tests.conftest import unique_email


ALL_DOMAIN_JOURNEYS = [
    (
        "engineering-technology",
        "ai-data-science",
        "ai-ml-engineer",
        "ml-pipeline-evaluation",
        [1, 1],
    ),
    (
        "science",
        "chemistry",
        "analytical-qc-chemist",
        "analytical-spectroscopy-qc",
        [1, 1],
    ),
    (
        "commerce-finance",
        "accounting",
        "statutory-audit-tax-associate",
        "tax-gst-statutory-compliance",
        [1, 1],
    ),
    (
        "management",
        "business-administration",
        "business-operations-strategy-analyst",
        "operations-supply-chain-opt",
        [1, 1],
    ),
    (
        "arts-humanities",
        "economics",
        "public-policy-economic-analyst",
        "public-policy-econometrics",
        [1, 1],
    ),
    (
        "medicine-healthcare",
        "pharmacy",
        "pharma-pv-regulatory-associate",
        "pharmacology-pvpi-safety",
        [1, 1],
    ),
    (
        "law",
        "intellectual-property",
        "ip-technology-policy-analyst",
        "ip-privacy-tech-compliance",
        [1, 1],
    ),
    (
        "agriculture-environmental",
        "food-technology",
        "food-safety-technologist",
        "food-safety-haccp-fssai",
        [1, 1],
    ),
    (
        "architecture-design",
        "architecture",
        "architectural-sustainable-bim-designer",
        "architectural-cad-sustainable-codes",
        [1, 1],
    ),
    (
        "polytechnic-vocational",
        "mechanical-trades",
        "cnc-precision-machining-technician",
        "cnc-machining-metrology-voc",
        [1, 1],
    ),
]


def test_all_10_domains_pass_catalogue_completeness_audit(client):
    cov_res = client.get("/api/v1/taxonomy/coverage")
    assert cov_res.status_code == 200
    cov = cov_res.json()

    assert cov["total_domains"] == 10
    assert cov["complete_domains"] == 10
    assert cov["total_fields"] >= 20
    assert cov["total_disciplines"] >= 88
    assert cov["total_careers"] >= 30
    assert cov["total_roles"] >= 90
    assert cov["total_certifications"] >= 10

    for d in cov["domains"]:
        assert d["is_complete"] is True, f"{d['domain_slug']} incomplete: {d['missing_areas']}"
        assert d["unmapped_disciplines_count"] == 0
        assert d["fields_count"] >= 2
        assert d["careers_count"] >= 3
        assert d["roles_count"] >= 9
        assert d["skills_count"] >= 6
        assert d["quizzes_count"] >= 12
        assert d["rubrics_count"] >= 2
        assert d["lab_projects_count"] >= 1
        assert d["certifications_count"] >= 1
        assert d["global_pathways_count"] >= 1

    # Verify hierarchy tree exposes fields + aliases and equivalences carry non-equivalence notices
    tree = client.get("/api/v1/taxonomy/tree").json()
    assert len(tree) == 10
    for dom in tree:
        assert len(dom["fields"]) >= 2

    eq_res = client.get("/api/v1/taxonomy/equivalences")
    assert eq_res.status_code == 200
    eqs = eq_res.json()
    assert len(eqs) >= 10
    assert any("Not automatically" in e["equivalence_note"] or "NOT" in e["equivalence_note"] for e in eqs)


def test_assessments_and_roadmaps_are_discipline_specific_and_institution_customizable(
    client, db_session, cleanup_users
):
    # Ensure Management, Science, and Agriculture careers require genuinely distinct skills & tasks
    mgmt = client.get("/api/v1/careers/business-operations-strategy-analyst").json()
    agri = client.get("/api/v1/careers/food-safety-technologist").json()
    eng = client.get("/api/v1/careers/civil-structural-bim-engineer").json()

    mgmt_skills = {r["skill_slug"] for r in mgmt["requirements"]}
    agri_skills = {r["skill_slug"] for r in agri["requirements"]}
    eng_skills = {r["skill_slug"] for r in eng["requirements"]}

    assert "operations-supply-chain-opt" in mgmt_skills
    assert "food-safety-haccp-fssai" in agri_skills
    assert "structural-cad-bim" in eng_skills
    assert "food-safety-haccp-fssai" not in mgmt_skills
    assert "structural-cad-bim" not in agri_skills
    assert len(mgmt["roles"]) == 3
    assert mgmt["internship_expectations"]

    rec_res = client.get("/api/v1/careers/business-operations-strategy-analyst/recommendations")
    assert rec_res.status_code == 200
    rec = rec_res.json()
    assert len(rec["certifications"]) >= 1
    assert len(rec["recommended_projects"]) >= 1

    # Verify Institution Custom Curriculum Config (with cross-tenant isolation)
    suffix = uuid4().hex[:8]
    sup_email = unique_email("cur_sup")
    adm_a_email = unique_email("cur_adma")
    adm_b_email = unique_email("cur_admb")
    cleanup_users.extend([sup_email, adm_a_email, adm_b_email])

    s_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Super Admin", "email": sup_email, "password": "StrongPassword123!"},
    )
    s_user = db_session.query(User).filter(User.email == sup_email).first()
    s_user.role = "super_admin"
    db_session.commit()
    s_headers = {"Authorization": f"Bearer {s_reg.json()['access_token']}"}

    inst_a = client.post(
        "/api/v1/institutions",
        headers=s_headers,
        json={"slug": f"cur-inst-a-{suffix}", "name": "Institute A"},
    ).json()
    inst_b = client.post(
        "/api/v1/institutions",
        headers=s_headers,
        json={"slug": f"cur-inst-b-{suffix}", "name": "Institute B"},
    ).json()

    a_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Admin A", "email": adm_a_email, "password": "StrongPassword123!"},
    )
    a_user = db_session.query(User).filter(User.email == adm_a_email).first()
    a_user.role = "institution_admin"
    a_user.institution_id = inst_a["id"]
    db_session.commit()
    a_headers = {"Authorization": f"Bearer {a_reg.json()['access_token']}"}

    b_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Admin B", "email": adm_b_email, "password": "StrongPassword123!"},
    )
    b_user = db_session.query(User).filter(User.email == adm_b_email).first()
    b_user.role = "institution_admin"
    b_user.institution_id = inst_b["id"]
    db_session.commit()
    b_headers = {"Authorization": f"Bearer {b_reg.json()['access_token']}"}

    cur_post = client.post(
        f"/api/v1/institutions/{inst_a['id']}/curricula",
        headers=a_headers,
        json={
            "custom_degree_name": "B.Tech Honours (Autonomous EV Track)",
            "custom_department_name": "School of Mobility & Controls",
            "mapped_career_slug": "ev-power-electronics-engineer",
            "curriculum_notes": "Maps AICTE minor credits cleanly.",
        },
    )
    assert cur_post.status_code == 201
    assert len(client.get(f"/api/v1/institutions/{inst_a['id']}/curricula", headers=a_headers).json()) == 1

    # Admin B cannot read or write Institute A custom curricula
    assert (
        client.get(f"/api/v1/institutions/{inst_a['id']}/curricula", headers=b_headers).status_code
        == 403
    )


@pytest.mark.parametrize(
    "domain_slug,discipline_slug,career_slug,quiz_skill,quiz_answers",
    ALL_DOMAIN_JOURNEYS,
)
def test_ten_domain_end_to_end_student_journeys(
    client,
    cleanup_users,
    domain_slug,
    discipline_slug,
    career_slug,
    quiz_skill,
    quiz_answers,
):
    tree = client.get("/api/v1/taxonomy/tree").json()
    dom = next(d for d in tree if d["slug"] == domain_slug)
    disc = next(x for x in dom["disciplines"] if x["slug"] == discipline_slug)
    qual = disc["qualifications"][0]
    dept = disc["departments"][0]

    email = unique_email(f"d10_{domain_slug[:6]}")
    cleanup_users.append(email)
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": f"Learner {domain_slug}", "email": email, "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    prof = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "full_name": f"Learner {domain_slug}",
            "college": "National Campus 360",
            "degree": qual["name"],
            "department": dept["name"],
            "pathway_type": dom["pathway_type"],
            "domain_id": dom["id"],
            "discipline_id": disc["id"],
            "qualification_id": qual["id"],
            "department_id": dept["id"],
            "academic_year": 2,
            "semester": 4,
            "target_career_slug": career_slug,
            "weekly_hours": 10,
            "career_goals": f"Master {career_slug}",
            "interests": discipline_slug,
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200

    # Claim target skill, pass domain-specific quiz, generate roadmap, inspect recommendations
    claim_res = client.put(
        "/api/v1/skills",
        headers=headers,
        json={"claims": [{"skill_slug": quiz_skill, "claimed_level": 4}]},
    )
    assert claim_res.status_code == 200

    quiz_get = client.get(f"/api/v1/quiz/{quiz_skill}", headers=headers)
    assert quiz_get.status_code == 200
    assert len(quiz_get.json()["questions"]) >= 2

    quiz_sub = client.post(
        f"/api/v1/quiz/{quiz_skill}/submit",
        headers=headers,
        json={"answers": quiz_answers},
    )
    assert quiz_sub.status_code == 200
    assert quiz_sub.json()["attempt"]["passed"] is True

    gap = client.get("/api/v1/analysis", headers=headers)
    assert gap.status_code == 200
    assert gap.json()["career_slug"] == career_slug
    assert gap.json()["evidenced_coverage"] > 0

    rm = client.post("/api/v1/roadmap/generate", headers=headers)
    assert rm.status_code == 200
    assert rm.json()["career_slug"] == career_slug
    assert len(rm.json()["stages"]) >= 1
