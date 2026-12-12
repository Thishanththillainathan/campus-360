from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import require_roles
from app.db.session import get_db
from app.models.advanced_learning import AssessmentTemplate
from app.models.assessment import QuizQuestion
from app.models.career import (
    CareerPath,
    CareerRequirement,
    CareerRole,
    CertificationRecord,
    Skill,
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
from app.models.user import User
from app.schemas.taxonomy import (
    CatalogueCoverageReport,
    DepartmentCreateRequest,
    DepartmentNode,
    DisciplineAliasItem,
    DisciplineCreateRequest,
    DisciplineNode,
    DomainCoverageSummary,
    DomainCreateRequest,
    DomainFieldNode,
    EducationDomainTree,
    QualificationCreateRequest,
    QualificationEquivalenceResponse,
    QualificationNode,
    SpecializationCreateRequest,
    SpecializationNode,
    TaxonomyImportPayload,
)

router = APIRouter(prefix="/taxonomy", tags=["taxonomy"])

ADMIN_ROLES = ("admin", "institution_admin", "super_admin")


@router.get("/tree", response_model=list[EducationDomainTree])
def get_taxonomy_tree(
    q: str | None = Query(default=None),
    domain_slug: str | None = Query(default=None),
    pathway_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[EducationDomainTree]:
    stmt = (
        select(EducationDomain)
        .where(EducationDomain.is_active.is_(True))
        .options(
            selectinload(EducationDomain.fields).selectinload(DomainField.disciplines),
            selectinload(EducationDomain.disciplines).selectinload(Discipline.qualifications),
            selectinload(EducationDomain.disciplines).selectinload(Discipline.aliases),
            selectinload(EducationDomain.disciplines)
            .selectinload(Discipline.departments)
            .selectinload(Department.specializations),
        )
        .order_by(EducationDomain.name)
    )
    if domain_slug:
        stmt = stmt.where(EducationDomain.slug == domain_slug)
    if pathway_type:
        stmt = stmt.where(EducationDomain.pathway_type == pathway_type)

    domains = db.scalars(stmt).all()
    query_lower = q.strip().lower() if q else None

    result: list[EducationDomainTree] = []
    for dom in domains:
        disc_nodes: list[DisciplineNode] = []
        for disc in sorted(dom.disciplines, key=lambda d: d.name):
            if not disc.is_active:
                continue
            if query_lower:
                matches = (
                    query_lower in dom.name.lower()
                    or query_lower in disc.name.lower()
                    or any(query_lower in q_item.name.lower() for q_item in disc.qualifications)
                    or any(query_lower in dept.name.lower() for dept in disc.departments)
                    or any(query_lower in al.alias_name.lower() for al in disc.aliases)
                )
                if not matches:
                    continue
            disc_nodes.append(
                DisciplineNode(
                    id=disc.id,
                    domain_id=disc.domain_id,
                    field_id=disc.field_id,
                    slug=disc.slug,
                    name=disc.name,
                    description=disc.description,
                    qualifications=[
                        QualificationNode.model_validate(ql)
                        for ql in sorted(disc.qualifications, key=lambda x: x.name)
                    ],
                    aliases=[
                        DisciplineAliasItem.model_validate(al)
                        for al in sorted(disc.aliases, key=lambda a: a.alias_name)
                    ],
                    departments=[
                        DepartmentNode(
                            id=dept.id,
                            discipline_id=dept.discipline_id,
                            slug=dept.slug,
                            name=dept.name,
                            institution_variation=dept.institution_variation,
                            specializations=[
                                SpecializationNode.model_validate(sp)
                                for sp in sorted(dept.specializations, key=lambda s: s.name)
                            ],
                        )
                        for dept in sorted(disc.departments, key=lambda x: x.name)
                    ],
                )
            )
        if query_lower and not disc_nodes and query_lower not in dom.name.lower():
            continue
        field_nodes = [
            DomainFieldNode(
                id=f.id,
                domain_id=f.domain_id,
                slug=f.slug,
                name=f.name,
                description=f.description,
                sort_order=f.sort_order,
                discipline_slugs=[d.slug for d in sorted(f.disciplines, key=lambda x: x.name)],
            )
            for f in sorted(dom.fields, key=lambda x: (x.sort_order, x.name))
        ]
        result.append(
            EducationDomainTree(
                id=dom.id,
                slug=dom.slug,
                name=dom.name,
                description=dom.description,
                pathway_type=dom.pathway_type,
                taxonomy_version=dom.taxonomy_version,
                fields=field_nodes,
                disciplines=disc_nodes,
            )
        )
    return result


@router.get("/equivalences", response_model=list[QualificationEquivalenceResponse])
def list_qualification_equivalences(
    country_code: str | None = Query(default=None),
    qualification_slug: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[QualificationEquivalenceResponse]:
    stmt = select(QualificationEquivalence).order_by(
        QualificationEquivalence.country_name, QualificationEquivalence.qualification_slug
    )
    if country_code:
        stmt = stmt.where(QualificationEquivalence.country_code == country_code.strip().upper())
    if qualification_slug:
        stmt = stmt.where(
            QualificationEquivalence.qualification_slug == qualification_slug.strip().lower()
        )
    rows = db.scalars(stmt).all()
    return [QualificationEquivalenceResponse.model_validate(r) for r in rows]


@router.get("/coverage", response_model=CatalogueCoverageReport)
def get_catalogue_coverage_report(db: Session = Depends(get_db)) -> CatalogueCoverageReport:
    domains = db.scalars(
        select(EducationDomain).where(EducationDomain.is_active.is_(True)).order_by(EducationDomain.name)
    ).all()
    domain_summaries: list[DomainCoverageSummary] = []

    for d in domains:
        fields_count = db.scalar(
            select(func.count(DomainField.id)).where(DomainField.domain_id == d.id)
        ) or 0
        discs = db.scalars(select(Discipline).where(Discipline.domain_id == d.id)).all()
        disc_ids = [x.id for x in discs]
        unmapped_discs = sum(1 for x in discs if x.field_id is None)
        quals_count = (
            db.scalar(select(func.count(Qualification.id)).where(Qualification.discipline_id.in_(disc_ids)))
            if disc_ids
            else 0
        ) or 0
        depts = (
            db.scalars(select(Department).where(Department.discipline_id.in_(disc_ids))).all()
            if disc_ids
            else []
        )
        dept_ids = [x.id for x in depts]
        specs_count = (
            db.scalar(select(func.count(Specialization.id)).where(Specialization.department_id.in_(dept_ids)))
            if dept_ids
            else 0
        ) or 0
        aliases_count = (
            db.scalar(select(func.count(DisciplineAlias.id)).where(DisciplineAlias.discipline_id.in_(disc_ids)))
            if disc_ids
            else 0
        ) or 0

        careers = db.scalars(select(CareerPath).where(CareerPath.domain_id == d.id)).all()
        career_ids = [c.id for c in careers]
        career_slugs = [c.slug for c in careers]
        roles_count = (
            db.scalar(select(func.count(CareerRole.id)).where(CareerRole.career_id.in_(career_ids)))
            if career_ids
            else 0
        ) or 0
        req_skill_ids = (
            list(
                set(
                    db.scalars(
                        select(CareerRequirement.skill_id).where(
                            CareerRequirement.career_id.in_(career_ids)
                        )
                    ).all()
                )
            )
            if career_ids
            else []
        )
        quizzes_count = (
            db.scalar(select(func.count(QuizQuestion.id)).where(QuizQuestion.skill_id.in_(req_skill_ids)))
            if req_skill_ids
            else 0
        ) or 0
        ltasks_count = (
            db.scalar(select(func.count(LearningTask.id)).where(LearningTask.skill_id.in_(req_skill_ids)))
            if req_skill_ids
            else 0
        ) or 0
        rubrics_count = (
            db.scalar(select(func.count(AssessmentTemplate.id)).where(AssessmentTemplate.skill_id.in_(req_skill_ids)))
            if req_skill_ids
            else 0
        ) or 0
        labs_count = db.scalar(select(func.count(LabProject.id)).where(LabProject.domain_id == d.id)) or 0
        iprompts_count = (
            db.scalar(select(func.count(InterviewPrompt.id)).where(InterviewPrompt.domain_slug == d.slug))
            or 0
        )
        certs_count = (
            db.scalar(select(func.count(CertificationRecord.id)).where(CertificationRecord.domain_id == d.id))
            or 0
        )
        global_count = (
            db.scalar(
                select(func.count(GlobalPathway.id)).where(GlobalPathway.career_slug.in_(career_slugs))
            )
            if career_slugs
            else 0
        ) or 0

        missing_areas: list[str] = []
        if fields_count == 0:
            missing_areas.append("fields")
        if unmapped_discs > 0:
            missing_areas.append(f"unmapped_disciplines({unmapped_discs})")
        if len(careers) < 2:
            missing_areas.append("careers(<2)")
        if roles_count == 0:
            missing_areas.append("roles")
        if len(req_skill_ids) == 0:
            missing_areas.append("skills")
        if quizzes_count == 0:
            missing_areas.append("quizzes")
        if rubrics_count == 0:
            missing_areas.append("rubrics")
        if labs_count == 0:
            missing_areas.append("lab_projects")
        if certs_count == 0:
            missing_areas.append("certifications")
        if global_count == 0:
            missing_areas.append("global_pathways")

        domain_summaries.append(
            DomainCoverageSummary(
                domain_slug=d.slug,
                domain_name=d.name,
                fields_count=int(fields_count),
                disciplines_count=len(discs),
                unmapped_disciplines_count=unmapped_discs,
                qualifications_count=int(quals_count),
                departments_count=len(depts),
                specializations_count=int(specs_count),
                aliases_count=int(aliases_count),
                careers_count=len(careers),
                roles_count=int(roles_count),
                skills_count=len(req_skill_ids),
                quizzes_count=int(quizzes_count),
                learning_tasks_count=int(ltasks_count),
                rubrics_count=int(rubrics_count),
                lab_projects_count=int(labs_count),
                interview_prompts_count=int(iprompts_count),
                certifications_count=int(certs_count),
                global_pathways_count=int(global_count),
                is_complete=(len(missing_areas) == 0),
                missing_areas=missing_areas,
            )
        )

    total_skills = db.scalar(select(func.count(Skill.id))) or 0
    return CatalogueCoverageReport(
        total_domains=len(domain_summaries),
        complete_domains=sum(1 for d in domain_summaries if d.is_complete),
        total_fields=sum(d.fields_count for d in domain_summaries),
        total_disciplines=sum(d.disciplines_count for d in domain_summaries),
        total_careers=sum(d.careers_count for d in domain_summaries),
        total_roles=sum(d.roles_count for d in domain_summaries),
        total_skills=int(total_skills),
        total_certifications=sum(d.certifications_count for d in domain_summaries),
        domains=domain_summaries,
    )


@router.post("/admin/domains", response_model=EducationDomainTree, status_code=status.HTTP_201_CREATED)
def create_domain(
    payload: DomainCreateRequest,
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> EducationDomainTree:
    if db.scalar(select(EducationDomain).where(EducationDomain.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="Domain slug already exists.")
    dom = EducationDomain(
        slug=payload.slug,
        name=payload.name.strip(),
        description=payload.description.strip(),
        pathway_type=payload.pathway_type,
    )
    db.add(dom)
    db.commit()
    db.refresh(dom)
    return EducationDomainTree(
        id=dom.id,
        slug=dom.slug,
        name=dom.name,
        description=dom.description,
        pathway_type=dom.pathway_type,
        taxonomy_version=dom.taxonomy_version,
        disciplines=[],
    )


@router.post("/admin/disciplines", response_model=DisciplineNode, status_code=status.HTTP_201_CREATED)
def create_discipline(
    payload: DisciplineCreateRequest,
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> DisciplineNode:
    if db.scalar(select(EducationDomain).where(EducationDomain.id == payload.domain_id)) is None:
        raise HTTPException(status_code=404, detail="Parent education domain not found.")
    if db.scalar(
        select(Discipline).where(
            Discipline.domain_id == payload.domain_id,
            Discipline.slug == payload.slug,
        )
    ):
        raise HTTPException(status_code=409, detail="Discipline slug already exists in this domain.")
    disc = Discipline(
        domain_id=payload.domain_id,
        slug=payload.slug,
        name=payload.name.strip(),
        description=payload.description.strip(),
    )
    db.add(disc)
    db.commit()
    db.refresh(disc)
    return DisciplineNode(
        id=disc.id,
        domain_id=disc.domain_id,
        slug=disc.slug,
        name=disc.name,
        description=disc.description,
    )


@router.post("/admin/qualifications", response_model=QualificationNode, status_code=status.HTTP_201_CREATED)
def create_qualification(
    payload: QualificationCreateRequest,
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> QualificationNode:
    if db.scalar(select(Discipline).where(Discipline.id == payload.discipline_id)) is None:
        raise HTTPException(status_code=404, detail="Parent discipline not found.")
    if db.scalar(
        select(Qualification).where(
            Qualification.discipline_id == payload.discipline_id,
            Qualification.slug == payload.slug,
        )
    ):
        raise HTTPException(status_code=409, detail="Qualification slug already exists in this discipline.")
    qual = Qualification(
        discipline_id=payload.discipline_id,
        slug=payload.slug,
        name=payload.name.strip(),
        level_type=payload.level_type,
        duration_years=payload.duration_years,
        pathway_type=payload.pathway_type,
    )
    db.add(qual)
    db.commit()
    db.refresh(qual)
    return QualificationNode.model_validate(qual)


@router.post("/admin/departments", response_model=DepartmentNode, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreateRequest,
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> DepartmentNode:
    if db.scalar(select(Discipline).where(Discipline.id == payload.discipline_id)) is None:
        raise HTTPException(status_code=404, detail="Parent discipline not found.")
    if db.scalar(
        select(Department).where(
            Department.discipline_id == payload.discipline_id,
            Department.slug == payload.slug,
        )
    ):
        raise HTTPException(status_code=409, detail="Department slug already exists in this discipline.")
    dept = Department(
        discipline_id=payload.discipline_id,
        slug=payload.slug,
        name=payload.name.strip(),
        institution_variation=payload.institution_variation,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return DepartmentNode(
        id=dept.id,
        discipline_id=dept.discipline_id,
        slug=dept.slug,
        name=dept.name,
        institution_variation=dept.institution_variation,
    )


@router.post("/admin/specializations", response_model=SpecializationNode, status_code=status.HTTP_201_CREATED)
def create_specialization(
    payload: SpecializationCreateRequest,
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> SpecializationNode:
    if db.scalar(select(Department).where(Department.id == payload.department_id)) is None:
        raise HTTPException(status_code=404, detail="Parent department not found.")
    if db.scalar(
        select(Specialization).where(
            Specialization.department_id == payload.department_id,
            Specialization.slug == payload.slug,
        )
    ):
        raise HTTPException(status_code=409, detail="Specialization slug already exists in this department.")
    spec = Specialization(
        department_id=payload.department_id,
        slug=payload.slug,
        name=payload.name.strip(),
    )
    db.add(spec)
    db.commit()
    db.refresh(spec)
    return SpecializationNode.model_validate(spec)


@router.get("/admin/export")
def export_taxonomy(
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    tree = get_taxonomy_tree(q=None, domain_slug=None, pathway_type=None, db=db)
    return {"taxonomy_version": "v1.0", "domains": [d.model_dump(mode="json") for d in tree]}


@router.post("/admin/import")
def import_taxonomy(
    payload: TaxonomyImportPayload,
    _admin: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    imported_domains = 0
    for item in payload.domains:
        slug = str(item.get("slug", "")).strip().lower()
        name = str(item.get("name", "")).strip()
        if not slug or not name:
            raise HTTPException(status_code=422, detail="Each domain must provide slug and name.")
        dom = db.scalar(select(EducationDomain).where(EducationDomain.slug == slug))
        if dom is None:
            dom = EducationDomain(
                slug=slug,
                name=name,
                description=str(item.get("description", name)),
                pathway_type=str(item.get("pathway_type", "academic")),
            )
            db.add(dom)
            db.flush()
            imported_domains += 1
        for d in item.get("disciplines", []):
            d_slug = str(d.get("slug", "")).strip().lower()
            d_name = str(d.get("name", "")).strip()
            if not d_slug or not d_name:
                continue
            existing_disc = db.scalar(
                select(Discipline).where(Discipline.domain_id == dom.id, Discipline.slug == d_slug)
            )
            if existing_disc is None:
                db.add(Discipline(domain_id=dom.id, slug=d_slug, name=d_name))
    db.commit()
    return {"imported_domains": imported_domains}
