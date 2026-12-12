def test_career_filtering_comparison_and_universal_competencies(client):
    # Filter by domain
    fin_list = client.get("/api/v1/careers?domain_slug=commerce-finance")
    assert fin_list.status_code == 200
    assert any(c["slug"] == "financial-analyst" for c in fin_list.json())

    # Career detail includes provenance & regulated disclaimer
    nurse = client.get("/api/v1/careers/clinical-public-health-nurse")
    assert nurse.status_code == 200
    nurse_data = nurse.json()
    assert nurse_data["source_url"].startswith("https://")
    assert nurse_data["verification_status"] == "verified"
    assert "Indian Nursing Council" in (nurse_data["regulated_disclaimer"] or "")

    # Compare up to 3 careers
    cmp_res = client.get(
        "/api/v1/careers/compare?slugs=data-analyst,financial-analyst,ux-ui-designer"
    )
    assert cmp_res.status_code == 200
    cmp_data = cmp_res.json()
    assert len(cmp_data["careers"]) == 3
    assert len(cmp_data["common_skills"]) >= 1
    assert "employment" in cmp_data["disclaimer"].lower()

    # Reject comparing 4 careers
    too_many = client.get(
        "/api/v1/careers/compare?slugs=data-analyst,financial-analyst,ux-ui-designer,manufacturing-engineer"
    )
    assert too_many.status_code == 422

    # Universal competencies filterable by family & reused across careers
    comm = client.get("/api/v1/competencies?competency_family=communication")
    assert comm.status_code == 200
    items = comm.json()
    assert len(items) >= 1
    tech_comm = next(i for i in items if i["slug"] == "technical-communication")
    assert len(tech_comm["career_slugs"]) >= 5
