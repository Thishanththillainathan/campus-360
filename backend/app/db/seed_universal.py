"""Idempotent seeder for M12 Career Intelligence and M13 Universal Competencies."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed_data.universal_skills_and_careers import (
    EXTRA_PREREQUISITES,
    UNIVERSAL_CAREERS_EXTRA,
    UNIVERSAL_CROSS_SKILLS,
)
from app.models.assessment import QuizQuestion
from app.models.career import CareerPath, CareerRequirement, Skill, SkillPrerequisite
from app.models.roadmap import LearningTask
from app.models.taxonomy import EducationDomain

BASE_CAREER_ENRICHMENTS = {
    "embedded-systems-engineer": {
        "domain_slug": "engineering-technology",
        "related_disciplines": [
            "Electronics and Communication Engineering",
            "Electrical and Electronics Engineering",
            "Mechatronics",
        ],
        "relevant_qualifications": ["B.Tech", "B.E.", "M.Tech"],
        "entry_requirements": "Strong C/Embedded C, microcontroller architecture, and serial protocol debugging.",
        "tools_technologies": ["GCC ARM", "FreeRTOS", "OpenOCD / GDB", "Logic Analyzer", "KiCad"],
        "practical_expectations": "Build bare-metal peripheral drivers and RTOS firmware projects.",
        "typical_responsibilities": [
            "Write deterministic C/Embedded C firmware and interrupt handlers",
            "Bring up UART/SPI/I2C/CAN interfaces and debug hardware faults",
            "Optimize power, memory footprint, and unit-test coverage",
        ],
        "industry_sectors": ["Automotive", "Consumer IoT", "Robotics", "Industrial Automation"],
        "further_education": ["M.Tech Embedded Systems", "ARM / Zephyr Specialization"],
        "alternative_careers": ["manufacturing-engineer", "full-stack-web-developer"],
        "source_title": "ARM Cortex-M & FreeRTOS Official Documentation",
        "source_url": "https://developer.arm.com/documentation",
        "source_type": "official_docs",
    },
    "full-stack-web-developer": {
        "domain_slug": "engineering-technology",
        "related_disciplines": ["Computer Science", "Information Technology", "BCA"],
        "relevant_qualifications": ["B.Tech", "B.E.", "B.Sc Computer Science", "BCA"],
        "entry_requirements": "TypeScript/React UI skills, REST API design, SQL modeling, and web security fundamentals.",
        "tools_technologies": ["React", "TypeScript", "FastAPI / Node", "PostgreSQL", "Docker"],
        "practical_expectations": "Ship deployed, tested, authenticated full-stack web applications.",
        "typical_responsibilities": [
            "Build accessible responsive frontend interfaces",
            "Implement validated REST APIs and relational schemas",
            "Enforce authentication, ownership checks, and CI tests",
        ],
        "industry_sectors": ["SaaS", "FinTech", "EdTech", "E-Commerce"],
        "further_education": ["M.Tech CS", "Cloud Architecture Certifications"],
        "alternative_careers": ["ux-ui-designer", "data-analyst"],
        "source_title": "MDN Web Docs & FastAPI Official Documentation",
        "source_url": "https://developer.mozilla.org/",
        "source_type": "official_docs",
    },
    "data-analyst": {
        "domain_slug": "science",
        "related_disciplines": ["Data Science", "Statistics", "Computer Science", "Business Analytics"],
        "relevant_qualifications": ["B.Tech", "B.Sc", "B.Com", "BBA"],
        "entry_requirements": "SQL fluency, Python/pandas data cleaning, statistics, and clear visualization.",
        "tools_technologies": ["PostgreSQL", "Python / pandas", "NumPy", "Matplotlib / BI"],
        "practical_expectations": "Clean real datasets, run hypothesis tests, and present decision memos.",
        "typical_responsibilities": [
            "Query and model relational metrics in SQL",
            "Run EDA, hypothesis tests, and A/B evaluations",
            "Communicate findings with clear, honest visualizations",
        ],
        "industry_sectors": ["Product Analytics", "FinTech", "Healthcare Ops", "E-Commerce"],
        "further_education": ["M.Sc Data Science", "MBA Business Analytics"],
        "alternative_careers": ["financial-analyst", "full-stack-web-developer"],
        "source_title": "NIST Engineering Statistics & pandas Documentation",
        "source_url": "https://pandas.pydata.org/docs/",
        "source_type": "official_docs",
    },
}


def seed_universal_catalog(db: Session) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    next_review = now + timedelta(days=180)

    domains_by_slug = {
        d.slug: d for d in db.scalars(select(EducationDomain)).all()
    }

    # 1. Seed M13 cross-disciplinary skills
    skill_by_slug = {s.slug: s for s in db.scalars(select(Skill)).all()}
    for item in UNIVERSAL_CROSS_SKILLS:
        skill = skill_by_slug.get(item["slug"])
        if skill is None:
            skill = Skill(
                slug=item["slug"],
                name=item["name"],
                category=item["category"],
                description=item["description"],
                competency_family=item["competency_family"],
                learning_outcomes_json=item["learning_outcomes"],
                assessment_methods_json=item["assessment_methods"],
                evidence_types_json=item["evidence_types"],
                source_title=item["source_title"],
                source_url=item["source_url"],
                source_type=item["source_type"],
                verification_status="verified",
                last_reviewed_at=now,
            )
            db.add(skill)
            db.flush()
            skill_by_slug[skill.slug] = skill
        else:
            skill.competency_family = item["competency_family"]
            skill.learning_outcomes_json = item["learning_outcomes"]
            skill.assessment_methods_json = item["assessment_methods"]
            skill.evidence_types_json = item["evidence_types"]
            skill.source_title = item["source_title"]
            skill.source_url = item["source_url"]
            skill.source_type = item["source_type"]
            skill.verification_status = "verified"
            skill.last_reviewed_at = now

        for idx, t_data in enumerate(item["tasks"], start=1):
            lt = db.scalar(
                select(LearningTask).where(
                    LearningTask.skill_id == skill.id,
                    LearningTask.order_index == idx,
                )
            )
            if lt is None:
                db.add(
                    LearningTask(
                        skill_id=skill.id,
                        order_index=idx,
                        title=t_data["title"],
                        task_type=t_data["task_type"],
                        description=t_data["description"],
                        resource_url=t_data["resource_url"],
                        estimated_hours=t_data["estimated_hours"],
                    )
                )

        for idx, q_data in enumerate(item["questions"], start=1):
            qq = db.scalar(
                select(QuizQuestion).where(
                    QuizQuestion.skill_id == skill.id,
                    QuizQuestion.order_index == idx,
                )
            )
            if qq is None:
                db.add(
                    QuizQuestion(
                        skill_id=skill.id,
                        order_index=idx,
                        prompt=q_data["prompt"],
                        options_json=q_data["options"],
                        correct_index=q_data["correct_index"],
                        explanation=q_data["explanation"],
                    )
                )

    # 2. Enrich existing 3 baseline careers with M12 provenance + domain links
    for slug, meta in BASE_CAREER_ENRICHMENTS.items():
        career = db.scalar(select(CareerPath).where(CareerPath.slug == slug))
        if career is not None:
            dom = domains_by_slug.get(meta["domain_slug"])
            career.domain_id = dom.id if dom else None
            career.related_disciplines_json = meta["related_disciplines"]
            career.relevant_qualifications_json = meta["relevant_qualifications"]
            career.entry_requirements = meta["entry_requirements"]
            career.tools_technologies_json = meta["tools_technologies"]
            career.practical_expectations = meta["practical_expectations"]
            career.typical_responsibilities_json = meta["typical_responsibilities"]
            career.industry_sectors_json = meta["industry_sectors"]
            career.further_education_json = meta["further_education"]
            career.alternative_careers_json = meta["alternative_careers"]
            career.source_title = meta["source_title"]
            career.source_url = meta["source_url"]
            career.source_type = meta["source_type"]
            career.verification_status = "verified"
            career.reviewer = "CAMPUS 360 Curriculum Review"
            career.last_reviewed_at = now
            career.next_review_at = next_review

    # 3. Seed M12 cross-disciplinary careers
    for c_data in UNIVERSAL_CAREERS_EXTRA:
        career = db.scalar(select(CareerPath).where(CareerPath.slug == c_data["slug"]))
        dom = domains_by_slug.get(c_data["domain_slug"])
        if career is None:
            career = CareerPath(
                slug=c_data["slug"],
                title=c_data["title"],
                description=c_data["description"],
                target_role_summary=c_data["target_role_summary"],
                framework_version="v1.0",
                is_active=True,
            )
            db.add(career)
            db.flush()

        career.domain_id = dom.id if dom else None
        career.related_disciplines_json = c_data["related_disciplines"]
        career.relevant_qualifications_json = c_data["relevant_qualifications"]
        career.entry_requirements = c_data["entry_requirements"]
        career.tools_technologies_json = c_data["tools_technologies"]
        career.practical_expectations = c_data["practical_expectations"]
        career.typical_responsibilities_json = c_data["typical_responsibilities"]
        career.industry_sectors_json = c_data["industry_sectors"]
        career.further_education_json = c_data["further_education"]
        career.alternative_careers_json = c_data["alternative_careers"]
        career.official_references_json = [
            {"title": c_data["source_title"], "url": c_data["source_url"]}
        ]
        career.source_title = c_data["source_title"]
        career.source_url = c_data["source_url"]
        career.source_type = c_data["source_type"]
        career.jurisdiction = c_data["jurisdiction"]
        career.verification_status = c_data["verification_status"]
        career.reviewer = "CAMPUS 360 Curriculum Review"
        career.last_reviewed_at = now
        career.next_review_at = next_review
        career.regulated_disclaimer = c_data["regulated_disclaimer"]

        for s_slug, req_lvl, wt, is_opt in c_data["requirements"]:
            skill = skill_by_slug[s_slug]
            req = db.scalar(
                select(CareerRequirement).where(
                    CareerRequirement.career_id == career.id,
                    CareerRequirement.skill_id == skill.id,
                )
            )
            if req is None:
                db.add(
                    CareerRequirement(
                        career_id=career.id,
                        skill_id=skill.id,
                        required_level=req_lvl,
                        importance_weight=wt,
                        is_optional=is_opt,
                    )
                )
            else:
                req.required_level = req_lvl
                req.importance_weight = wt
                req.is_optional = is_opt

    # 4. Extra prerequisites
    for s_slug, p_slug, min_lvl in EXTRA_PREREQUISITES:
        skill = skill_by_slug[s_slug]
        prereq = skill_by_slug[p_slug]
        edge = db.scalar(
            select(SkillPrerequisite).where(
                SkillPrerequisite.skill_id == skill.id,
                SkillPrerequisite.prerequisite_skill_id == prereq.id,
            )
        )
        if edge is None:
            db.add(
                SkillPrerequisite(
                    skill_id=skill.id,
                    prerequisite_skill_id=prereq.id,
                    min_level=min_lvl,
                )
            )

    db.commit()
    return {
        "extra_skills": len(UNIVERSAL_CROSS_SKILLS),
        "extra_careers": len(UNIVERSAL_CAREERS_EXTRA),
    }
