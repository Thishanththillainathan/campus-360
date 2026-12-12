from app.models.user import User
from tests.conftest import unique_email


def test_taxonomy_tree_all_domains_and_filtering(db_session, client):
    from app.db.seed_taxonomy import seed_taxonomy

    summary = seed_taxonomy(db_session)
    assert summary["domains"] >= 10

    res = client.get("/api/v1/taxonomy/tree")
    assert res.status_code == 200
    domains = res.json()
    slugs = {d["slug"] for d in domains}
    assert {
        "engineering-technology",
        "arts-humanities",
        "science",
        "commerce-finance",
        "management",
        "medicine-healthcare",
        "law",
        "agriculture-environmental",
        "architecture-design",
        "polytechnic-vocational",
    }.issubset(slugs)

    voc = client.get("/api/v1/taxonomy/tree?pathway_type=vocational")
    assert voc.status_code == 200
    assert any(d["slug"] == "polytechnic-vocational" for d in voc.json())

    nursing = client.get("/api/v1/taxonomy/tree?q=Nursing")
    assert nursing.status_code == 200
    assert any(d["slug"] == "medicine-healthcare" for d in nursing.json())


def test_taxonomy_admin_rbac_parent_validation_and_profile_mapping(client, db_session, cleanup_users):
    student_email = unique_email("tax_stu")
    admin_email = unique_email("tax_adm")
    cleanup_users.extend([student_email, admin_email])

    stu_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "BCom Student", "email": student_email, "password": "StrongPassword123!"},
    )
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}

    # Student cannot call admin taxonomy endpoints
    forbidden = client.post(
        "/api/v1/taxonomy/admin/domains",
        headers=stu_headers,
        json={"slug": "test-dom", "name": "Test Dom", "description": "Forbidden"},
    )
    assert forbidden.status_code == 403

    # Register admin and promote in DB
    adm_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Taxonomy Admin", "email": admin_email, "password": "StrongPassword123!"},
    )
    adm_user = db_session.query(User).filter(User.email == admin_email).first()
    adm_user.role = "super_admin"
    db_session.commit()
    adm_headers = {"Authorization": f"Bearer {adm_reg.json()['access_token']}"}

    # Export works for admin
    exp = client.get("/api/v1/taxonomy/admin/export", headers=adm_headers)
    assert exp.status_code == 200
    assert len(exp.json()["domains"]) >= 10

    # Duplicate domain rejected with 409
    dup = client.post(
        "/api/v1/taxonomy/admin/domains",
        headers=adm_headers,
        json={"slug": "commerce-finance", "name": "Duplicate", "description": "Dup"},
    )
    assert dup.status_code == 409

    # Profile rejects mismatched domain + discipline
    tree = client.get("/api/v1/taxonomy/tree").json()
    comm = next(d for d in tree if d["slug"] == "commerce-finance")
    law = next(d for d in tree if d["slug"] == "law")
    comm_disc = comm["disciplines"][0]
    law_disc = law["disciplines"][0]

    bad_profile = client.put(
        "/api/v1/profile",
        headers=stu_headers,
        json={
            "domain_id": comm["id"],
            "discipline_id": law_disc["id"],
            "weekly_hours": 10,
        },
    )
    assert bad_profile.status_code == 422

    # Valid Commerce + Finance profile succeeds
    good_profile = client.put(
        "/api/v1/profile",
        headers=stu_headers,
        json={
            "college": "SRCC",
            "pathway_type": "academic",
            "domain_id": comm["id"],
            "discipline_id": comm_disc["id"],
            "qualification_id": comm_disc["qualifications"][0]["id"],
            "department_id": comm_disc["departments"][0]["id"],
            "specialization_id": comm_disc["departments"][0]["specializations"][0]["id"],
            "target_career_slug": "data-analyst",
            "weekly_hours": 10,
            "onboarding_completed": True,
        },
    )
    assert good_profile.status_code == 200
    assert good_profile.json()["domain_id"] == comm["id"]
