"""Idempotent catalog & configuration seeder for Ecosystem Upgrade Modules 9-16."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.campus_and_learning import (
    CampusEvent,
    LearningResource,
    OpportunitySkillMapping,
)
from app.models.career import Skill
from app.models.credentials import CareerReadinessConfig
from app.models.ecosystem import CommunityGroup
from app.models.lab_and_placement import CompanyProfile
from app.models.opportunities import Opportunity
from app.models.roadmap import LearningTask

OPPORTUNITY_SKILL_RULES: list[dict] = [
    {
        "match_keyword": "Embedded",
        "skill_slugs": [("c-programming", 2, True), ("microcontrollers-gpio", 2, True)],
        "min_academic_year": 2,
        "max_academic_year": 4,
        "departments": [],
        "min_readiness_score": 45.0,
        "careers": ["embedded-systems-engineer"],
    },
    {
        "match_keyword": "Smart India",
        "skill_slugs": [("python-core", 2, False), ("react-frontend", 2, False)],
        "min_academic_year": 1,
        "max_academic_year": 4,
        "departments": [],
        "min_readiness_score": 30.0,
        "careers": ["full-stack-developer", "data-analyst"],
    },
    {
        "match_keyword": "Data",
        "skill_slugs": [("sql-relational", 2, True), ("python-core", 2, True)],
        "min_academic_year": 2,
        "max_academic_year": 4,
        "departments": [],
        "min_readiness_score": 40.0,
        "careers": ["data-analyst"],
    },
]

CAMPUS_EVENTS_SEED: list[dict] = [
    {
        "title": "Rack It Up 2026 — Engineering Readiness Showcase",
        "category": "hackathon",
        "organizer": "CAMPUS 360 Innovation Cell",
        "location": "Main Innovation Hall & Online",
        "description": "Demonstrate verified project portfolios, peer team builds, and career readiness roadmaps.",
        "days_offset": 10,
        "capacity": 250,
    },
    {
        "title": "Placement Aptitude & Technical Mock Drive",
        "category": "placement",
        "organizer": "Training & Placement Cell",
        "location": "Placement Seminar Hall B",
        "description": "Timed quantitative, logical, and core CS fundamentals assessment with structured review.",
        "days_offset": 6,
        "capacity": 180,
    },
    {
        "title": "Git, Open-Source & Evidence-Based Portfolio Workshop",
        "category": "workshop",
        "organizer": "Developer Student Guild",
        "location": "CS Lab 302",
        "description": "Hands-on clinic on linking GitHub repositories, live demos, and reviewable evidence to your Skill Passport.",
        "days_offset": 4,
        "capacity": 90,
    },
]

CLUBS_SEED: list[dict] = [
    {
        "slug": "club-systems-hardware",
        "name": "Embedded & Systems Engineering Society",
        "group_type": "club",
        "category": "technical",
        "join_policy": "open",
        "domain_slug": "engineering-technology",
        "description": "Peer build sprints on firmware, RTOS, IoT telemetry, and hardware validation.",
    },
    {
        "slug": "club-algorithms-placement",
        "name": "Competitive Coding & Placement Prep Guild",
        "group_type": "club",
        "category": "career",
        "join_policy": "open",
        "domain_slug": "engineering-technology",
        "description": "Weekly mock interviews, data structures peer circles, and resume review clinics.",
    },
]


def seed_ecosystem_upgrade(db: Session) -> dict[str, int]:
    """Seed configurable readiness weights, skill-mapped learning resources, events, and opportunity rules."""
    cfg_added = 0
    if db.scalar(select(CareerReadinessConfig).where(CareerReadinessConfig.config_key == "default")) is None:
        db.add(CareerReadinessConfig(config_key="default"))
        cfg_added = 1

    # Hydrate curated LearningResource catalog directly from existing Skill LearningTask entries
    skills_by_slug = {s.slug: s for s in db.scalars(select(Skill)).all()}
    existing_resource_urls = set(db.scalars(select(LearningResource.url)).all())
    res_added = 0
    tasks = db.scalars(select(LearningTask)).all()
    for lt in tasks:
        if not lt.resource_url or lt.resource_url in existing_resource_urls:
            continue
        existing_resource_urls.add(lt.resource_url)
        db.add(
            LearningResource(
                skill_id=lt.skill_id,
                title=lt.title,
                resource_type=lt.task_type or "reading",
                url=lt.resource_url,
                provider="CAMPUS 360 Curriculum",
                difficulty="intermediate" if (lt.estimated_hours or 2) >= 4 else "beginner",
                estimated_minutes=(lt.estimated_hours or 2) * 60,
                description=lt.description,
                is_active=True,
            )
        )
        res_added += 1

    # Map existing opportunities to structured eligibility + skills
    opps = db.scalars(select(Opportunity)).all()
    opp_map_added = 0
    for opp in opps:
        for rule in OPPORTUNITY_SKILL_RULES:
            if rule["match_keyword"].lower() in opp.title.lower() or rule["match_keyword"].lower() in opp.type.lower():
                if opp.min_academic_year is None:
                    opp.min_academic_year = rule["min_academic_year"]
                if opp.max_academic_year is None:
                    opp.max_academic_year = rule["max_academic_year"]
                if opp.min_readiness_score is None:
                    opp.min_readiness_score = rule["min_readiness_score"]
                if not opp.recommended_career_slugs_json:
                    opp.recommended_career_slugs_json = rule["careers"]
                for slug, req_lvl, mandatory in rule["skill_slugs"]:
                    sk = skills_by_slug.get(slug)
                    if sk is None:
                        continue
                    exists = db.scalar(
                        select(OpportunitySkillMapping).where(
                            OpportunitySkillMapping.opportunity_id == opp.id,
                            OpportunitySkillMapping.skill_id == sk.id,
                        )
                    )
                    if exists is None:
                        db.add(
                            OpportunitySkillMapping(
                                opportunity_id=opp.id,
                                skill_id=sk.id,
                                required_level=req_lvl,
                                is_mandatory=mandatory,
                            )
                        )
                        opp_map_added += 1

    # Enrich existing CompanyProfile eligibility defaults if unset
    for comp in db.scalars(select(CompanyProfile)).all():
        if comp.min_academic_year is None:
            comp.min_academic_year = 3
        if comp.min_readiness_score is None:
            comp.min_readiness_score = 55.0

    # Campus events catalog
    events_added = 0
    existing_event_titles = set(db.scalars(select(CampusEvent.title)).all())
    now = datetime.now(timezone.utc)
    for ev in CAMPUS_EVENTS_SEED:
        if ev["title"] not in existing_event_titles:
            start_dt = now + timedelta(days=ev["days_offset"])
            db.add(
                CampusEvent(
                    title=ev["title"],
                    category=ev["category"],
                    organizer=ev["organizer"],
                    location=ev["location"],
                    description=ev["description"],
                    event_date=start_dt,
                    end_date=start_dt + timedelta(hours=3),
                    capacity=ev["capacity"],
                    is_active=True,
                )
            )
            events_added += 1

    # Student clubs via existing CommunityGroup model
    clubs_added = 0
    for c in CLUBS_SEED:
        if db.scalar(select(CommunityGroup).where(CommunityGroup.slug == c["slug"])) is None:
            db.add(CommunityGroup(**c))
            clubs_added += 1

    db.commit()
    return {
        "readiness_configs": cfg_added,
        "learning_resources": res_added,
        "opportunity_skill_mappings": opp_map_added,
        "campus_events": events_added,
        "campus_clubs": clubs_added,
    }
