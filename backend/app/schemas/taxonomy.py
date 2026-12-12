from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SpecializationNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    department_id: UUID
    slug: str
    name: str


class DepartmentNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    discipline_id: UUID
    slug: str
    name: str
    institution_variation: str | None = None
    specializations: list[SpecializationNode] = []


class QualificationNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    discipline_id: UUID
    slug: str
    name: str
    level_type: str
    duration_years: int
    pathway_type: str


class DisciplineAliasItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    discipline_id: UUID
    alias_name: str
    country_code: str
    system_tag: str


class DisciplineNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    domain_id: UUID
    field_id: UUID | None = None
    slug: str
    name: str
    description: str
    qualifications: list[QualificationNode] = []
    departments: list[DepartmentNode] = []
    aliases: list[DisciplineAliasItem] = []


class DomainFieldNode(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    domain_id: UUID
    slug: str
    name: str
    description: str
    sort_order: int = 0
    discipline_slugs: list[str] = []


class EducationDomainTree(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    slug: str
    name: str
    description: str
    pathway_type: str
    taxonomy_version: str
    fields: list[DomainFieldNode] = []
    disciplines: list[DisciplineNode] = []


class QualificationEquivalenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    qualification_slug: str
    country_code: str
    country_name: str
    local_title: str
    accreditation_body: str
    equivalence_note: str
    official_source_url: str
    verification_status: str


class DomainCoverageSummary(BaseModel):
    domain_slug: str
    domain_name: str
    fields_count: int
    disciplines_count: int
    unmapped_disciplines_count: int
    qualifications_count: int
    departments_count: int
    specializations_count: int
    aliases_count: int
    careers_count: int
    roles_count: int
    skills_count: int
    quizzes_count: int
    learning_tasks_count: int
    rubrics_count: int
    lab_projects_count: int
    interview_prompts_count: int
    certifications_count: int
    global_pathways_count: int
    is_complete: bool
    missing_areas: list[str]


class CatalogueCoverageReport(BaseModel):
    total_domains: int
    complete_domains: int
    total_fields: int
    total_disciplines: int
    total_careers: int
    total_roles: int
    total_skills: int
    total_certifications: int
    domains: list[DomainCoverageSummary]


class DomainCreateRequest(BaseModel):
    slug: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=140)
    description: str = Field(..., min_length=2, max_length=500)
    pathway_type: str = Field(default="academic", max_length=32)

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "-")


class DisciplineCreateRequest(BaseModel):
    domain_id: UUID
    slug: str = Field(..., min_length=2, max_length=100)
    name: str = Field(..., min_length=2, max_length=140)
    description: str = Field(default="", max_length=500)

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "-")


class QualificationCreateRequest(BaseModel):
    discipline_id: UUID
    slug: str = Field(..., min_length=2, max_length=100)
    name: str = Field(..., min_length=2, max_length=140)
    level_type: str = Field(default="undergraduate", max_length=40)
    duration_years: int = Field(default=3, ge=1, le=8)
    pathway_type: str = Field(default="academic", max_length=32)

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "-")


class DepartmentCreateRequest(BaseModel):
    discipline_id: UUID
    slug: str = Field(..., min_length=2, max_length=100)
    name: str = Field(..., min_length=2, max_length=160)
    institution_variation: str | None = Field(default=None, max_length=160)

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "-")


class SpecializationCreateRequest(BaseModel):
    department_id: UUID
    slug: str = Field(..., min_length=2, max_length=100)
    name: str = Field(..., min_length=2, max_length=160)

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "-")


class TaxonomyImportPayload(BaseModel):
    domains: list[dict] = Field(..., min_length=1, max_length=50)
