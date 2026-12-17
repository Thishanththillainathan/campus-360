"""Idempotent seed runner for CAMPUS 360 career tracks, skills, DAG prerequisites, tasks, and quizzes."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed_data.careers import CAREERS_SEED, PREREQUISITES_SEED
from app.db.seed_data.embedded_skills import EMBEDDED_AND_SHARED_SKILLS
from app.db.seed_data.universal_skills_and_careers import (
    EXTRA_PREREQUISITES,
    UNIVERSAL_CROSS_SKILLS,
)
from app.db.seed_data.web_data_skills import WEB_AND_DATA_SKILLS
from app.db.seed_assessments import seed_assessment_templates
from app.db.seed_domain_catalogue import seed_all_domains
from app.db.seed_ecosystem import seed_ecosystem
from app.db.seed_ecosystem_upgrade import seed_ecosystem_upgrade
from app.db.seed_lab_placement import seed_lab_and_placement
from app.db.seed_semifinal import seed_semifinal_modules
from app.db.seed_taxonomy import seed_taxonomy
from app.db.seed_universal import seed_universal_catalog
from app.db.session import SessionLocal
from app.engine.graph import validate_acyclic_and_depths
from app.engine.types import PrerequisiteEdge
from app.models.assessment import QuizQuestion
from app.models.career import CareerPath, CareerRequirement, Skill, SkillPrerequisite
from app.models.roadmap import LearningTask


def validate_seed_graph() -> dict[str, int]:
    """Validate all seeded skills and prerequisite edges form an acyclic DAG."""
    all_skills = EMBEDDED_AND_SHARED_SKILLS + WEB_AND_DATA_SKILLS + UNIVERSAL_CROSS_SKILLS
    skill_slugs = {item["slug"] for item in all_skills}
    edges = [
        PrerequisiteEdge(skill_slug=s, prerequisite_slug=p, min_level=lvl)
        for s, p, lvl in (PREREQUISITES_SEED + EXTRA_PREREQUISITES)
    ]
    return validate_acyclic_and_depths(skill_slugs, edges)


def seed_database(db: Session) -> dict[str, int]:
    """
    Seed careers, skills, prerequisites, learning tasks, and quiz questions idempotently.
    Validates prerequisite DAG acyclicity before mutating the database.
    """
    validate_seed_graph()

    all_skills = EMBEDDED_AND_SHARED_SKILLS + WEB_AND_DATA_SKILLS
    skill_by_slug: dict[str, Skill] = {}

    for item in all_skills:
        skill = db.scalar(select(Skill).where(Skill.slug == item["slug"]))
        if skill is None:
            skill = Skill(
                slug=item["slug"],
                name=item["name"],
                category=item["category"],
                description=item["description"],
            )
            db.add(skill)
            db.flush()
        else:
            skill.name = item["name"]
            skill.category = item["category"]
            skill.description = item["description"]
        skill_by_slug[skill.slug] = skill

        # Learning tasks (idempotent by skill_id + order_index)
        for idx, task_data in enumerate(item["tasks"], start=1):
            task = db.scalar(
                select(LearningTask).where(
                    LearningTask.skill_id == skill.id,
                    LearningTask.order_index == idx,
                )
            )
            if task is None:
                task = LearningTask(
                    skill_id=skill.id,
                    order_index=idx,
                    title=task_data["title"],
                    task_type=task_data["task_type"],
                    description=task_data["description"],
                    resource_url=task_data["resource_url"],
                    estimated_hours=task_data["estimated_hours"],
                )
                db.add(task)
            else:
                task.title = task_data["title"]
                task.task_type = task_data["task_type"]
                task.description = task_data["description"]
                task.resource_url = task_data["resource_url"]
                task.estimated_hours = task_data["estimated_hours"]

        # Quiz questions (idempotent by skill_id + order_index)
        for idx, q_data in enumerate(item["questions"], start=1):
            question = db.scalar(
                select(QuizQuestion).where(
                    QuizQuestion.skill_id == skill.id,
                    QuizQuestion.order_index == idx,
                )
            )
            if question is None:
                question = QuizQuestion(
                    skill_id=skill.id,
                    order_index=idx,
                    prompt=q_data["prompt"],
                    options_json=q_data["options"],
                    correct_index=q_data["correct_index"],
                    explanation=q_data["explanation"],
                )
                db.add(question)
            else:
                question.prompt = q_data["prompt"]
                question.options_json = q_data["options"]
                question.correct_index = q_data["correct_index"]
                question.explanation = q_data["explanation"]

    # Careers and requirements
    for career_data in CAREERS_SEED:
        career = db.scalar(
            select(CareerPath).where(CareerPath.slug == career_data["slug"])
        )
        if career is None:
            career = CareerPath(
                slug=career_data["slug"],
                title=career_data["title"],
                description=career_data["description"],
                target_role_summary=career_data["target_role_summary"],
                framework_version=career_data["framework_version"],
                is_active=True,
            )
            db.add(career)
            db.flush()
        else:
            career.title = career_data["title"]
            career.description = career_data["description"]
            career.target_role_summary = career_data["target_role_summary"]
            career.framework_version = career_data["framework_version"]

        for skill_slug, required_level, weight in career_data["requirements"]:
            skill = skill_by_slug[skill_slug]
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
                        required_level=required_level,
                        importance_weight=weight,
                    )
                )
            else:
                req.required_level = required_level
                req.importance_weight = weight

    # Prerequisites
    for skill_slug, prereq_slug, min_level in PREREQUISITES_SEED:
        skill = skill_by_slug[skill_slug]
        prereq = skill_by_slug[prereq_slug]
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
                    min_level=min_level,
                )
            )
        else:
            edge.min_level = min_level

    db.commit()
    tax_summary = seed_taxonomy(db)
    uni_summary = seed_universal_catalog(db)
    tmpl_count = seed_assessment_templates(db)
    lab_summary = seed_lab_and_placement(db)
    eco_summary = seed_ecosystem(db)
    domain_catalog = seed_all_domains(db)
    semifinal_summary = seed_semifinal_modules(db)
    upgrade_summary = seed_ecosystem_upgrade(db)
    return {
        "careers": len(CAREERS_SEED) + uni_summary["extra_careers"],
        "skills": len(all_skills) + uni_summary["extra_skills"],
        "prerequisites": len(PREREQUISITES_SEED) + len(EXTRA_PREREQUISITES),
        "assessment_templates": tmpl_count,
        "expanded_domains": len(domain_catalog),
        **lab_summary,
        **eco_summary,
        **tax_summary,
        **semifinal_summary,
        **upgrade_summary,
    }


def main() -> None:
    db = SessionLocal()
    try:
        summary = seed_database(db)
        print(f"Seed complete: {summary}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
