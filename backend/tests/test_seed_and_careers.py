import pytest
from sqlalchemy import func, select

from app.db.seed import seed_database, validate_seed_graph
from app.engine.graph import CycleDetectedError, validate_acyclic_and_depths
from app.engine.types import PrerequisiteEdge
from app.models.career import CareerPath, CareerRequirement, Skill, SkillPrerequisite


def test_seed_is_idempotent_and_populates_all_careers(db_session, client):
    first = seed_database(db_session)
    second = seed_database(db_session)
    assert first == second

    assert db_session.scalar(select(func.count(CareerPath.id))) >= 11
    assert db_session.scalar(select(func.count(Skill.id))) >= 55
    assert db_session.scalar(select(func.count(CareerRequirement.id))) >= 80
    assert db_session.scalar(select(func.count(SkillPrerequisite.id))) > 0

    list_res = client.get("/api/v1/careers")
    assert list_res.status_code == 200
    slugs = {c["slug"]: c["skill_count"] for c in list_res.json()}
    assert slugs["embedded-systems-engineer"] == 17
    assert slugs["full-stack-web-developer"] == 15
    assert slugs["data-analyst"] == 15
    assert "financial-analyst" in slugs
    assert "clinical-public-health-nurse" in slugs
    assert "corporate-legal-research-associate" in slugs

    detail_res = client.get("/api/v1/careers/embedded-systems-engineer")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["skill_count"] == 17
    can_skill = next(r for r in detail["requirements"] if r["skill_slug"] == "can-bus")
    prereq_slugs = {p["skill_slug"] for p in can_skill["prerequisites"]}
    assert prereq_slugs == {"embedded-c", "uart-spi-i2c"}


def test_seed_graph_is_acyclic_and_cycle_detection_fails_loudly():
    depths = validate_seed_graph()
    assert depths["c-programming"] == 0
    assert depths["embedded-c"] == 1
    assert depths["uart-spi-i2c"] == 2
    assert depths["can-bus"] == 3

    with pytest.raises(CycleDetectedError):
        validate_acyclic_and_depths(
            {"a", "b", "c"},
            [
                PrerequisiteEdge("b", "a"),
                PrerequisiteEdge("c", "b"),
                PrerequisiteEdge("a", "c"),
            ],
        )
