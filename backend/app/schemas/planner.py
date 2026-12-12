from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

PlannerPriority = Literal["low", "medium", "high"]
PlannerStatus = Literal["todo", "in_progress", "done"]


class PlannerTaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)
    due_date: date | None = None
    priority: PlannerPriority = "medium"
    status: PlannerStatus = "todo"
    roadmap_task_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Task title must be at least 2 characters")
        return cleaned


class PlannerTaskUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)
    due_date: date | None = None
    priority: PlannerPriority | None = None
    status: PlannerStatus | None = None
    roadmap_task_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_optional_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Task title must be at least 2 characters")
        return cleaned


class PlannerTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    roadmap_task_id: UUID | None
    roadmap_task_title: str | None = None
    title: str
    notes: str | None
    due_date: date | None
    priority: PlannerPriority
    status: PlannerStatus
    created_at: datetime
    updated_at: datetime
