"""Idempotent domain-by-domain catalogue seeder covering all 10 CAMPUS 360 domains."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.graph import validate_acyclic_and_depths
from app.engine.types import PrerequisiteEdge
from app.models.advanced_learning import AssessmentTemplate
from app.models.assessment import QuizQuestion
from app.models.career import (
    CareerPath,
    CareerRequirement,
    CareerRole,
    CertificationRecord,
    Skill,
    SkillPrerequisite,
)
from app.models.ecosystem import GlobalPathway
from app.models.lab_and_placement import InterviewPrompt, LabProject
from app.models.roadmap import LearningTask
from app.models.taxonomy import (
    Department,
    Discipline,
    DisciplineAlias,
    DomainField,
    EducationDomain,
    Qualification,
    QualificationEquivalence,
    Specialization,
)


def seed_single_domain_catalog(db: Session, catalog: dict) -> dict[str, int]:
    """Upsert one domain's complete hierarchy, careers, roles, skills, assessments, and governance."""
    now = datetime.now(timezone.utc)
    next_review = now + timedelta(days=180)
    domain_slug = catalog["domain_slug"]

    domain = db.scalar(select(EducationDomain).where(EducationDomain.slug == domain_slug))
    if domain is None:
        raise ValueError(f"Unknown domain slug in domain catalog: {domain_slug}")

    counts = {
        "fields": 0,
        "aliases": 0,
        "equivalences": 0,
        "skills": 0,
        "careers": 0,
        "roles": 0,
        "certifications": 0,
        "rubrics": 0,
        "labs": 0,
        "interview_prompts": 0,
        "global_pathways": 0,
    }

    disciplines_by_slug = {
        d.slug: d
        for d in db.scalars(select(Discipline).where(Discipline.domain_id == domain.id)).all()
    }

    # 1. Domain Fields & Discipline-to-Field Mapping
    for f_slug, f_name, f_desc, sort_order, disc_slugs in catalog.get("fields", []):
        field = db.scalar(
            select(DomainField).where(
                DomainField.domain_id == domain.id, DomainField.slug == f_slug
            )
        )
        if field is None:
            field = DomainField(
                domain_id=domain.id,
                slug=f_slug,
                name=f_name,
                description=f_desc,
                sort_order=sort_order,
            )
            db.add(field)
            db.flush()
            counts["fields"] += 1
        else:
            field.name = f_name
            field.description = f_desc
            field.sort_order = sort_order
        for d_slug in disc_slugs:
            disc = disciplines_by_slug.get(d_slug)
            if disc is not None:
                disc.field_id = field.id

    # 2. Extra regional qualifications / departments if specified
    for d_slug, quals in catalog.get("extra_qualifications", []):
        disc = disciplines_by_slug.get(d_slug)
        if disc is None:
            continue
        for q_slug, q_name, level_type, duration_years, pathway_type in quals:
            existing_q = db.scalar(
                select(Qualification).where(
                    Qualification.discipline_id == disc.id, Qualification.slug == q_slug
                )
            )
            if existing_q is None:
                db.add(
                    Qualification(
                        discipline_id=disc.id,
                        slug=q_slug,
                        name=q_name,
                        level_type=level_type,
                        duration_years=duration_years,
                        pathway_type=pathway_type,
                    )
                )

    for d_slug, dept_slug, dept_name, spec_names in catalog.get("extra_departments", []):
        disc = disciplines_by_slug.get(d_slug)
        if disc is None:
            continue
        dept = db.scalar(
            select(Department).where(
                Department.discipline_id == disc.id, Department.slug == dept_slug
            )
        )
        if dept is None:
            dept = Department(discipline_id=disc.id, slug=dept_slug, name=dept_name)
            db.add(dept)
            db.flush()
        for sp_name in spec_names:
            sp_slug = sp_name.lower().replace("&", "and").replace("/", "-").replace(" ", "-")
            if (
                db.scalar(
                    select(Specialization).where(
                        Specialization.department_id == dept.id,
                        Specialization.slug == sp_slug,
                    )
                )
                is None
            ):
                db.add(Specialization(department_id=dept.id, slug=sp_slug, name=sp_name))

    # 3. Discipline Aliases
    for d_slug, alias_name, country_code, system_tag in catalog.get("aliases", []):
        disc = disciplines_by_slug.get(d_slug)
        if disc is None:
            continue
        if (
            db.scalar(
                select(DisciplineAlias).where(
                    DisciplineAlias.discipline_id == disc.id,
                    DisciplineAlias.alias_name == alias_name,
                    DisciplineAlias.country_code == country_code,
                )
            )
            is None
        ):
            db.add(
                DisciplineAlias(
                    discipline_id=disc.id,
                    alias_name=alias_name,
                    country_code=country_code,
                    system_tag=system_tag,
                )
            )
            counts["aliases"] += 1

    # 4. International Qualification Equivalences (strictly with non-equivalence notes)
    for (
        q_slug,
        country_code,
        country_name,
        local_title,
        accred_body,
        eq_note,
        official_url,
    ) in catalog.get("equivalences", []):
        existing_eq = db.scalar(
            select(QualificationEquivalence).where(
                QualificationEquivalence.qualification_slug == q_slug,
                QualificationEquivalence.country_code == country_code,
            )
        )
        if existing_eq is None:
            db.add(
                QualificationEquivalence(
                    qualification_slug=q_slug,
                    country_code=country_code,
                    country_name=country_name,
                    local_title=local_title,
                    accreditation_body=accred_body,
                    equivalence_note=eq_note,
                    official_source_url=official_url,
                    verification_status="verified",
                    last_reviewed_at=now,
                )
            )
            counts["equivalences"] += 1

    # 5. Domain Skills + Learning Tasks + MCQ Quizzes
    skills_by_slug = {s.slug: s for s in db.scalars(select(Skill)).all()}
    for sk in catalog.get("skills", []):
        skill = skills_by_slug.get(sk["slug"])
        if skill is None:
            skill = Skill(
                slug=sk["slug"],
                name=sk["name"],
                category=sk["category"],
                competency_family=sk["competency_family"],
                description=sk["description"],
                learning_outcomes_json=sk["learning_outcomes"],
                assessment_methods_json=sk["assessment_methods"],
                evidence_types_json=sk["evidence_types"],
                source_title=sk["source_title"],
                source_url=sk["source_url"],
                source_type=sk["source_type"],
                verification_status="verified",
                content_version="v2.0",
                last_reviewed_at=now,
            )
            db.add(skill)
            db.flush()
            skills_by_slug[skill.slug] = skill
            counts["skills"] += 1

        existing_tasks = {
            lt.title
            for lt in db.scalars(
                select(LearningTask).where(LearningTask.skill_id == skill.id)
            ).all()
        }
        for idx, t_item in enumerate(sk.get("tasks", []), start=1):
            if t_item["title"] not in existing_tasks:
                db.add(
                    LearningTask(
                        skill_id=skill.id,
                        title=t_item["title"],
                        task_type=t_item["task_type"],
                        description=t_item["description"],
                        resource_url=t_item["resource_url"],
                        estimated_hours=t_item["estimated_hours"],
                        order_index=len(existing_tasks) + idx,
                    )
                )

        existing_q = {
            qq.prompt
            for qq in db.scalars(
                select(QuizQuestion).where(QuizQuestion.skill_id == skill.id)
            ).all()
        }
        for idx, q_item in enumerate(sk.get("questions", []), start=1):
            if q_item["prompt"] not in existing_q:
                db.add(
                    QuizQuestion(
                        skill_id=skill.id,
                        prompt=q_item["prompt"],
                        options_json=q_item["options"],
                        correct_index=q_item["correct_index"],
                        explanation=q_item["explanation"],
                        order_index=len(existing_q) + idx,
                    )
                )

    # 6. Prerequisites + DAG validation across ALL existing skills
    for skill_slug, prereq_slug, min_level in catalog.get("prerequisites", []):
        sk = skills_by_slug.get(skill_slug)
        pr = skills_by_slug.get(prereq_slug)
        if sk is None or pr is None:
            continue
        if (
            db.scalar(
                select(SkillPrerequisite).where(
                    SkillPrerequisite.skill_id == sk.id,
                    SkillPrerequisite.prerequisite_skill_id == pr.id,
                )
            )
            is None
        ):
            db.add(
                SkillPrerequisite(
                    skill_id=sk.id,
                    prerequisite_skill_id=pr.id,
                    min_level=min_level,
                )
            )
    db.flush()

    id_to_slug = {s.id: s.slug for s in db.scalars(select(Skill)).all()}
    all_edges = [
        PrerequisiteEdge(
            skill_slug=id_to_slug[e.skill_id],
            prerequisite_slug=id_to_slug[e.prerequisite_skill_id],
            min_level=e.min_level,
        )
        for e in db.scalars(select(SkillPrerequisite)).all()
        if e.skill_id in id_to_slug and e.prerequisite_skill_id in id_to_slug
    ]
    validate_acyclic_and_depths(set(id_to_slug.values()), all_edges)

    # 7. Enrich existing careers + add new careers & CareerRole entries
    for slug, patch in catalog.get("career_enrichments", {}).items():
        career = db.scalar(select(CareerPath).where(CareerPath.slug == slug))
        if career is None:
            continue
        career.domain_id = domain.id
        if patch.get("discipline_slug"):
            career.discipline_slug = patch["discipline_slug"]
        if patch.get("internship_expectations"):
            career.internship_expectations = patch["internship_expectations"]
        if patch.get("progression_pathways"):
            career.progression_pathways_json = patch["progression_pathways"]
        if patch.get("certifications"):
            career.certifications_json = patch["certifications"]
        if patch.get("roles"):
            for r_data in patch["roles"]:
                _upsert_role(db, career, r_data, now, counts)

    for c_data in catalog.get("careers", []):
        career = db.scalar(select(CareerPath).where(CareerPath.slug == c_data["slug"]))
        if career is None:
            career = CareerPath(
                slug=c_data["slug"],
                title=c_data["title"],
                description=c_data["description"],
                target_role_summary=c_data["target_role_summary"],
                framework_version="v2.0",
                domain_id=domain.id,
                discipline_slug=c_data.get("discipline_slug"),
                related_disciplines_json=c_data["related_disciplines"],
                relevant_qualifications_json=c_data["relevant_qualifications"],
                entry_requirements=c_data["entry_requirements"],
                tools_technologies_json=c_data["tools_technologies"],
                practical_expectations=c_data["practical_expectations"],
                internship_expectations=c_data.get("internship_expectations"),
                typical_responsibilities_json=c_data["typical_responsibilities"],
                industry_sectors_json=c_data["industry_sectors"],
                further_education_json=c_data["further_education"],
                alternative_careers_json=c_data["alternative_careers"],
                progression_pathways_json=c_data.get("progression_pathways", []),
                certifications_json=c_data.get("certifications_summary", []),
                source_title=c_data["source_title"],
                source_url=c_data["source_url"],
                source_type=c_data["source_type"],
                jurisdiction=c_data["jurisdiction"],
                verification_status="verified",
                last_reviewed_at=now,
                next_review_at=next_review,
                regulated_disclaimer=c_data.get("regulated_disclaimer"),
            )
            db.add(career)
            db.flush()
            counts["careers"] += 1

        for sk_slug, req_lvl, imp_weight in c_data["requirements"]:
            sk = skills_by_slug.get(sk_slug)
            if sk is None:
                continue
            if (
                db.scalar(
                    select(CareerRequirement).where(
                        CareerRequirement.career_id == career.id,
                        CareerRequirement.skill_id == sk.id,
                    )
                )
                is None
            ):
                db.add(
                    CareerRequirement(
                        career_id=career.id,
                        skill_id=sk.id,
                        required_level=req_lvl,
                        importance_weight=imp_weight,
                    )
                )

        for r_data in c_data.get("roles", []):
            _upsert_role(db, career, r_data, now, counts)

    # 8. Certifications
    for cert in catalog.get("certifications", []):
        if db.scalar(select(CertificationRecord).where(CertificationRecord.slug == cert["slug"])) is None:
            db.add(
                CertificationRecord(
                    slug=cert["slug"],
                    name=cert["name"],
                    issuing_body=cert["issuing_body"],
                    domain_id=domain.id,
                    discipline_slug=cert.get("discipline_slug"),
                    career_slug=cert.get("career_slug"),
                    jurisdiction=cert["jurisdiction"],
                    level_type=cert.get("level_type", "professional"),
                    official_url=cert["official_url"],
                    notes=cert.get("notes", ""),
                    verification_status="verified",
                    last_reviewed_at=now,
                )
            )
            counts["certifications"] += 1

    # 9. Rubric Assessment Templates
    for tmpl in catalog.get("rubric_templates", []):
        sk = skills_by_slug.get(tmpl["skill_slug"])
        if sk is None:
            continue
        if (
            db.scalar(
                select(AssessmentTemplate).where(
                    AssessmentTemplate.skill_id == sk.id,
                    AssessmentTemplate.title == tmpl["title"],
                )
            )
            is None
        ):
            db.add(
                AssessmentTemplate(
                    skill_id=sk.id,
                    assessment_type=tmpl["assessment_type"],
                    title=tmpl["title"],
                    instructions=tmpl["instructions"],
                    rubric_json=tmpl["rubric"],
                    max_score=tmpl.get("max_score", 100),
                    passing_score=tmpl.get("passing_score", 70.0),
                    accommodations_json={"extra_time_supported": True, "screen_reader_friendly": True},
                    is_active=True,
                )
            )
            counts["rubrics"] += 1

    # 10. Lab Projects
    for lab in catalog.get("lab_projects", []):
        if db.scalar(select(LabProject).where(LabProject.slug == lab["slug"])) is None:
            db.add(
                LabProject(
                    slug=lab["slug"],
                    domain_id=domain.id,
                    discipline_name=lab["discipline_name"],
                    title=lab["title"],
                    project_type=lab["project_type"],
                    difficulty=lab.get("difficulty", "intermediate"),
                    objectives_json=lab["objectives"],
                    instructions=lab["instructions"],
                    deliverables_json=lab["deliverables"],
                    rubric_json=lab["rubric"],
                    required_skills_json=lab["required_skills"],
                    prerequisites_json=lab.get("prerequisites", []),
                    evidence_requirements=lab["evidence_requirements"],
                    estimated_hours=lab.get("estimated_hours", 12),
                )
            )
            counts["labs"] += 1

    # 11. Interview Prompts
    for ip in catalog.get("interview_prompts", []):
        if (
            db.scalar(
                select(InterviewPrompt).where(
                    InterviewPrompt.domain_slug == domain_slug,
                    InterviewPrompt.prompt == ip["prompt"],
                )
            )
            is None
        ):
            db.add(
                InterviewPrompt(
                    domain_slug=domain_slug,
                    discipline_name=ip["discipline_name"],
                    prompt_type=ip["prompt_type"],
                    prompt=ip["prompt"],
                    guidance=ip["guidance"],
                    rubric_points_json=ip["rubric_points"],
                )
            )
            counts["interview_prompts"] += 1

    # 12. Global Pathways
    for gp in catalog.get("global_pathways", []):
        if db.scalar(select(GlobalPathway).where(GlobalPathway.slug == gp["slug"])) is None:
            db.add(
                GlobalPathway(
                    slug=gp["slug"],
                    country_code=gp["country_code"],
                    country_name=gp["country_name"],
                    career_slug=gp.get("career_slug"),
                    pathway_title=gp["pathway_title"],
                    qualification_summary=gp["qualification_summary"],
                    licensing_body=gp.get("licensing_body"),
                    language_requirements=gp.get("language_requirements"),
                    further_education_options=gp.get("further_education_options"),
                    document_checklist_json=gp["document_checklist"],
                    is_official_rule=gp.get("is_official_rule", True),
                    disclaimer=gp["disclaimer"],
                    source_title=gp["source_title"],
                    source_url=gp["source_url"],
                    source_type=gp["source_type"],
                    jurisdiction=gp["jurisdiction"],
                    verification_status="verified",
                    last_reviewed_at=now,
                )
            )
            counts["global_pathways"] += 1

    db.commit()
    return counts


def seed_all_domains(db: Session) -> dict[str, dict[str, int]]:
    """Run idempotent domain-by-domain seeding across all 10 CAMPUS 360 domains."""
    from app.db.seed_data.domains.agriculture_environmental import AGRI_ENV_CATALOG
    from app.db.seed_data.domains.architecture_design import ARCHITECTURE_DESIGN_CATALOG
    from app.db.seed_data.domains.arts_humanities import ARTS_HUMANITIES_CATALOG
    from app.db.seed_data.domains.commerce_finance import COMMERCE_CATALOG
    from app.db.seed_data.domains.engineering_technology import ENGINEERING_CATALOG
    from app.db.seed_data.domains.law import LAW_CATALOG
    from app.db.seed_data.domains.management import MANAGEMENT_CATALOG
    from app.db.seed_data.domains.medicine_healthcare import MEDICINE_HEALTHCARE_CATALOG
    from app.db.seed_data.domains.polytechnic_vocational import POLYTECHNIC_CATALOG
    from app.db.seed_data.domains.science import SCIENCE_CATALOG

    results: dict[str, dict[str, int]] = {}
    for catalog in (
        ENGINEERING_CATALOG,
        SCIENCE_CATALOG,
        COMMERCE_CATALOG,
        MANAGEMENT_CATALOG,
        ARTS_HUMANITIES_CATALOG,
        MEDICINE_HEALTHCARE_CATALOG,
        LAW_CATALOG,
        AGRI_ENV_CATALOG,
        ARCHITECTURE_DESIGN_CATALOG,
        POLYTECHNIC_CATALOG,
    ):
        results[catalog["domain_slug"]] = seed_single_domain_catalog(db, catalog)
    return results


def _upsert_role(
    db: Session, career: CareerPath, r_data: dict, now: datetime, counts: dict[str, int]
) -> None:
    if db.scalar(select(CareerRole).where(CareerRole.slug == r_data["slug"])) is None:
        db.add(
            CareerRole(
                career_id=career.id,
                slug=r_data["slug"],
                title=r_data["title"],
                seniority_tier=r_data["seniority_tier"],
                summary=r_data["summary"],
                typical_skills_json=r_data["typical_skills"],
                career_progression_note=r_data["progression_note"],
                industry_sectors_json=r_data["industry_sectors"],
                source_title=r_data.get("source_title", career.source_title),
                source_url=r_data.get("source_url", career.source_url),
                verification_status="verified",
                last_reviewed_at=now,
            )
        )
        counts["roles"] += 1
