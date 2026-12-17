from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

TeamVisibility = Literal["public", "private"]
JoinRequestDecision = Literal["approved", "rejected"]
TeamTaskStatus = Literal["todo", "in_progress", "done"]


class TeamCreateRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=160)
    description: str = Field(..., min_length=10, max_length=3000)
    category: str = Field(default="software", min_length=2, max_length=60)
    project_id: UUID | None = None
    max_members: int = Field(default=5, ge=2, le=20)
    visibility: TeamVisibility = "public"
    required_skill_slugs: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("name", "description")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


class TeamUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, min_length=10, max_length=3000)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    max_members: int | None = Field(default=None, ge=2, le=20)
    visibility: TeamVisibility | None = None
    required_skill_slugs: list[str] | None = Field(default=None, max_length=20)


class TeamSkillItem(BaseModel):
    skill_id: UUID
    skill_slug: str
    skill_name: str


class TeamMemberItem(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    role: str
    responsibilities: str | None
    joined_at: datetime


class TeamResponse(BaseModel):
    id: UUID
    owner_id: UUID
    owner_name: str
    name: str
    description: str
    category: str
    project_id: UUID | None
    max_members: int
    visibility: str
    member_count: int
    is_member: bool
    is_owner: bool
    my_request_status: str | None = None
    required_skills: list[TeamSkillItem]
    members: list[TeamMemberItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class TeamJoinRequestCreate(BaseModel):
    message: str | None = Field(default=None, max_length=1000)


class TeamJoinRequestDecision(BaseModel):
    status: JoinRequestDecision


class TeamJoinRequestResponse(BaseModel):
    id: UUID
    team_id: UUID
    team_name: str
    user_id: UUID
    user_name: str
    message: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class TeamMemberUpdateRequest(BaseModel):
    role: str | None = Field(default=None, min_length=2, max_length=40)
    responsibilities: str | None = Field(default=None, max_length=240)


class TeamTaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    assigned_to: UUID | None = None
    milestone: str | None = Field(default=None, max_length=120)
    due_at: datetime | None = None


class TeamTaskUpdateRequest(BaseModel):
    status: TeamTaskStatus | None = None
    assigned_to: UUID | None = None
    milestone: str | None = Field(default=None, max_length=120)


class TeamTaskResponse(BaseModel):
    id: UUID
    team_id: UUID
    assigned_to: UUID | None
    assigned_to_name: str | None = None
    title: str
    description: str | None
    status: str
    milestone: str | None
    due_at: datetime | None
    created_at: datetime
    updated_at: datetime
