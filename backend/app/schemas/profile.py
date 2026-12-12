from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

PathwayType = Literal["academic", "vocational", "certification"]


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    full_name: str
    email: EmailStr
    college: str | None = None
    degree: str | None = None
    department: str | None = None
    domain_id: UUID | None = None
    discipline_id: UUID | None = None
    qualification_id: UUID | None = None
    department_id: UUID | None = None
    specialization_id: UUID | None = None
    pathway_type: str = "academic"
    academic_year: int | None = None
    semester: int | None = None
    target_career_slug: str | None = None
    weekly_hours: int
    career_goals: str | None = None
    interests: str | None = None
    onboarding_completed: bool
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    college: str | None = Field(default=None, max_length=200)
    degree: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=120)
    domain_id: UUID | None = None
    discipline_id: UUID | None = None
    qualification_id: UUID | None = None
    department_id: UUID | None = None
    specialization_id: UUID | None = None
    pathway_type: PathwayType | None = None
    academic_year: int | None = Field(default=None, ge=1, le=6)
    semester: int | None = Field(default=None, ge=1, le=12)
    target_career_slug: str | None = Field(default=None, max_length=80)
    weekly_hours: int = Field(default=10, ge=1, le=80)
    career_goals: str | None = Field(default=None, max_length=1000)
    interests: str | None = Field(default=None, max_length=500)
    onboarding_completed: bool | None = None

    @field_validator("full_name", "college", "degree", "department", "career_goals", "interests")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None

    @field_validator("target_career_slug")
    @classmethod
    def normalize_career_slug(cls, value: str | None) -> str | None:
        if value is None or value.strip() == "":
            return None
        return value.strip().lower()
