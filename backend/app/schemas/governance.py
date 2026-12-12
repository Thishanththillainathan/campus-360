from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

LocaleCode = Literal["en", "ta", "hi"]


class AccessibilityPrefResponse(BaseModel):
    locale: LocaleCode
    font_scale: int
    high_contrast: bool
    reduced_motion: bool
    screen_reader_hints: bool


class AccessibilityPrefUpdateRequest(BaseModel):
    locale: LocaleCode = "en"
    font_scale: Literal[100, 112, 125] = 100
    high_contrast: bool = False
    reduced_motion: bool = False
    screen_reader_hints: bool = True


class InstitutionCreateRequest(BaseModel):
    slug: str = Field(..., min_length=2, max_length=100)
    name: str = Field(..., min_length=2, max_length=200)
    institution_type: str = Field(default="university", max_length=48)
    country: str = Field(default="India", max_length=80)

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "-")


class CampusCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    city: str = Field(default="", max_length=120)


class CohortCreateRequest(BaseModel):
    campus_id: UUID | None = None
    department_name: str = Field(..., min_length=2, max_length=140)
    program_name: str = Field(..., min_length=2, max_length=140)
    batch_year: int = Field(..., ge=2020, le=2035)
    name: str = Field(..., min_length=2, max_length=160)


class CohortMemberAddRequest(BaseModel):
    user_id: UUID
    member_role: Literal["student", "faculty"] = "student"


class InstitutionCareerConfigRequest(BaseModel):
    career_slug: str
    is_featured: bool = True
    custom_notes: str | None = Field(default=None, max_length=500)


class InstitutionCurriculumRequest(BaseModel):
    custom_degree_name: str = Field(..., min_length=2, max_length=160)
    custom_department_name: str = Field(..., min_length=2, max_length=160)
    mapped_discipline_id: UUID | None = None
    mapped_career_slug: str | None = Field(default=None, max_length=80)
    curriculum_notes: str | None = Field(default=None, max_length=1000)
