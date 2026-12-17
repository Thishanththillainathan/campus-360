from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator

OpportunityType = Literal[
    "internship",
    "hackathon",
    "scholarship",
    "workshop",
    "technical_competition",
    "student_ambassador",
    "conference",
    "training_program",
]
OpportunityStatus = Literal["active", "expired", "archived"]
OpportunityApplicationStatus = Literal[
    "SAVED",
    "APPLIED",
    "SHORTLISTED",
    "SELECTED",
    "REJECTED",
    "WITHDRAWN",
]


class OpportunityCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    type: OpportunityType
    organizer: str = Field(..., min_length=2, max_length=180)
    description: str = Field(..., min_length=10, max_length=5000)
    eligibility: str = Field(default="", max_length=2000)
    location: str = Field(default="Remote / India", max_length=160)
    application_url: HttpUrl
    deadline: date | None = None
    status: OpportunityStatus = "active"

    @field_validator("title", "organizer", "description")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class OpportunityUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    type: OpportunityType | None = None
    organizer: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    eligibility: str | None = Field(default=None, max_length=2000)
    location: str | None = Field(default=None, max_length=160)
    application_url: HttpUrl | None = None
    deadline: date | None = None
    status: OpportunityStatus | None = None


class OpportunityResponse(BaseModel):
    id: UUID
    title: str
    type: str
    organizer: str
    description: str
    eligibility: str
    location: str
    application_url: str
    deadline: date | None
    status: str
    is_expired: bool = False
    is_bookmarked: bool = False
    my_application_id: UUID | None = None
    my_application_status: str | None = None
    created_at: datetime
    updated_at: datetime


class OpportunityApplyRequest(BaseModel):
    status: OpportunityApplicationStatus = "APPLIED"
    notes: str | None = Field(default=None, max_length=1500)


class OpportunityApplicationUpdateRequest(BaseModel):
    status: OpportunityApplicationStatus | None = None
    notes: str | None = Field(default=None, max_length=1500)


class OpportunityApplicationResponse(BaseModel):
    id: UUID
    opportunity_id: UUID
    opportunity_title: str
    opportunity_type: str
    organizer: str
    deadline: date | None
    application_url: str
    status: str
    applied_at: datetime | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
