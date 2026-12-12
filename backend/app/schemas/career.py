from datetime import datetime
from pydantic import BaseModel, ConfigDict


class CareerRoleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    slug: str
    title: str
    seniority_tier: str
    summary: str
    typical_skills: list[str] = []
    career_progression_note: str
    industry_sectors: list[str] = []


class CertificationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    slug: str
    name: str
    issuing_body: str
    jurisdiction: str
    level_type: str
    official_url: str
    notes: str
    verification_status: str


class CareerSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    description: str
    target_role_summary: str
    framework_version: str
    skill_count: int
    domain_slug: str | None = None
    domain_name: str | None = None
    discipline_slug: str | None = None
    related_disciplines: list[str] = []
    relevant_qualifications: list[str] = []
    verification_status: str = "verified"
    jurisdiction: str = "India / Global"
    regulated_disclaimer: str | None = None


class CareerSkillRequirementResponse(BaseModel):
    skill_slug: str
    skill_name: str
    category: str
    competency_family: str = "technical"
    description: str
    required_level: int
    importance_weight: int
    is_optional: bool = False
    prerequisites: list[dict]


class CareerDetailResponse(CareerSummaryResponse):
    entry_requirements: str | None = None
    tools_technologies: list[str] = []
    practical_expectations: str | None = None
    internship_expectations: str | None = None
    typical_responsibilities: list[str] = []
    industry_sectors: list[str] = []
    further_education: list[str] = []
    alternative_careers: list[str] = []
    progression_pathways: list[str] = []
    roles: list[CareerRoleItem] = []
    certifications: list[CertificationItem] = []
    official_references: list[dict] = []
    source_title: str | None = None
    source_url: str | None = None
    source_type: str = "official_docs"
    reviewer: str | None = None
    last_reviewed_at: datetime | None = None
    next_review_at: datetime | None = None
    requirements: list[CareerSkillRequirementResponse]


class CareerComparisonResponse(BaseModel):
    careers: list[CareerSummaryResponse]
    common_skills: list[dict]
    career_specific_skills: dict[str, list[dict]]
    qualification_differences: dict[str, list[str]]
    practical_differences: dict[str, str | None]
    disclaimer: str = (
        "Educational career guidance only. CAMPUS 360 compares documented skill "
        "requirements and does not guarantee employment or job eligibility."
    )


class CareerRecommendationsResponse(BaseModel):
    career_slug: str
    career_title: str
    certifications: list[CertificationItem]
    recommended_projects: list[dict]
    internship_expectations: str | None
    progression_pathways: list[str]


class UniversalCompetencyResponse(BaseModel):
    slug: str
    name: str
    category: str
    competency_family: str
    description: str
    learning_outcomes: list[str]
    assessment_methods: list[str]
    evidence_types: list[str]
    content_version: str
    source_title: str | None
    source_url: str | None
    source_type: str
    verification_status: str
    last_reviewed_at: datetime | None
    career_slugs: list[str]
