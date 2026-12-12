"""Idempotent seeder for the M11 Universal Education Taxonomy."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed_data.taxonomy import TAXONOMY_SEED
from app.models.taxonomy import (
    Department,
    Discipline,
    EducationDomain,
    Qualification,
    Specialization,
)
from app.models.user import StudentProfile


def seed_taxonomy(db: Session) -> dict[str, int]:
    domain_count = 0
    discipline_count = 0
    qualification_count = 0
    department_count = 0
    specialization_count = 0

    for dom_data in TAXONOMY_SEED:
        domain = db.scalar(
            select(EducationDomain).where(EducationDomain.slug == dom_data["slug"])
        )
        if domain is None:
            domain = EducationDomain(
                slug=dom_data["slug"],
                name=dom_data["name"],
                description=dom_data["description"],
                pathway_type=dom_data["pathway_type"],
                taxonomy_version="v1.0",
                is_active=True,
            )
            db.add(domain)
            db.flush()
        else:
            domain.name = dom_data["name"]
            domain.description = dom_data["description"]
            domain.pathway_type = dom_data["pathway_type"]
        domain_count += 1

        for disc_data in dom_data["disciplines"]:
            disc = db.scalar(
                select(Discipline).where(
                    Discipline.domain_id == domain.id,
                    Discipline.slug == disc_data["slug"],
                )
            )
            if disc is None:
                disc = Discipline(
                    domain_id=domain.id,
                    slug=disc_data["slug"],
                    name=disc_data["name"],
                    description=f"{disc_data['name']} pathway under {domain.name}.",
                    is_active=True,
                )
                db.add(disc)
                db.flush()
            else:
                disc.name = disc_data["name"]
            discipline_count += 1

            for q_slug, q_name, lvl_type, dur, p_type in disc_data["qualifications"]:
                qual = db.scalar(
                    select(Qualification).where(
                        Qualification.discipline_id == disc.id,
                        Qualification.slug == q_slug,
                    )
                )
                if qual is None:
                    db.add(
                        Qualification(
                            discipline_id=disc.id,
                            slug=q_slug,
                            name=q_name,
                            level_type=lvl_type,
                            duration_years=dur,
                            pathway_type=p_type,
                        )
                    )
                else:
                    qual.name = q_name
                    qual.level_type = lvl_type
                    qual.duration_years = dur
                    qual.pathway_type = p_type
                qualification_count += 1

            for dept_slug, dept_name, spec_names in disc_data["departments"]:
                dept = db.scalar(
                    select(Department).where(
                        Department.discipline_id == disc.id,
                        Department.slug == dept_slug,
                    )
                )
                if dept is None:
                    dept = Department(
                        discipline_id=disc.id,
                        slug=dept_slug,
                        name=dept_name,
                    )
                    db.add(dept)
                    db.flush()
                else:
                    dept.name = dept_name
                department_count += 1

                for spec_name in spec_names:
                    spec_slug = (
                        spec_name.lower()
                        .replace("&", "and")
                        .replace("/", "-")
                        .replace(" ", "-")
                    )
                    spec = db.scalar(
                        select(Specialization).where(
                            Specialization.department_id == dept.id,
                            Specialization.slug == spec_slug,
                        )
                    )
                    if spec is None:
                        db.add(
                            Specialization(
                                department_id=dept.id,
                                slug=spec_slug,
                                name=spec_name,
                            )
                        )
                    else:
                        spec.name = spec_name
                    specialization_count += 1

    db.flush()

    # Backfill existing engineering profiles gently without overwriting explicit taxonomy links
    eng_domain = db.scalar(
        select(EducationDomain).where(EducationDomain.slug == "engineering-technology")
    )
    ece_disc = db.scalar(
        select(Discipline).where(Discipline.slug == "electronics-communication-engineering")
    )
    if eng_domain and ece_disc:
        unmapped = db.scalars(
            select(StudentProfile).where(StudentProfile.domain_id.is_(None))
        ).all()
        for prof in unmapped:
            if prof.target_career_slug == "embedded-systems-engineer" or (
                prof.department and "ece" in prof.department.lower()
            ):
                prof.domain_id = eng_domain.id
                prof.discipline_id = ece_disc.id

    db.commit()
    return {
        "domains": domain_count,
        "disciplines": discipline_count,
        "qualifications": qualification_count,
        "departments": department_count,
        "specializations": specialization_count,
    }
