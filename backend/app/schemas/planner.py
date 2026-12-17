from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

PlannerPriority = Literal["low", "medium", "high"]
PlannerStatus = Literal["todo", "in_progress", "done"]
PlannerTaskKind = Literal["study", "assignment"]
EventType = Literal["academic", "class", "exam", "workshop", "personal"]
GoalPeriod = Literal["weekly", "monthly", "milestone"]
GoalStatus = Literal["active", "completed", "paused"]


class PlannerTaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)
    due_date: date | None = None
    priority: PlannerPriority = "medium"
    status: PlannerStatus = "todo"
    roadmap_task_id: UUID | None = None
    task_kind: PlannerTaskKind = "study"
    subject: str | None = Field(default=None, max_length=120)
    category_id: UUID | None = None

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
    task_kind: PlannerTaskKind | None = None
    subject: str | None = Field(default=None, max_length=120)
    category_id: UUID | None = None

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
    category_id: UUID | None = None
    category_name: str | None = None
    task_kind: str = "study"
    subject: str | None = None
    title: str
    notes: str | None
    due_date: date | None
    priority: PlannerPriority
    status: PlannerStatus
    created_at: datetime
    updated_at: datetime


class TaskCategoryResponse(BaseModel):
    id: UUID
    slug: str
    name: str


class StudentEventCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    event_type: EventType = "academic"
    start_at: datetime
    end_at: datetime | None = None
    description: str | None = Field(default=None, max_length=2000)


class StudentEventUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    event_type: EventType | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    description: str | None = Field(default=None, max_length=2000)


class StudentEventResponse(BaseModel):
    id: UUID
    title: str
    event_type: EventType
    start_at: datetime
    end_at: datetime | None
    description: str | None
    created_at: datetime
    updated_at: datetime


class LearningGoalCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    goal_period: GoalPeriod = "weekly"
    target_date: date | None = None
    progress: int = Field(default=0, ge=0, le=100)


class LearningGoalUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    goal_period: GoalPeriod | None = None
    target_date: date | None = None
    status: GoalStatus | None = None
    progress: int | None = Field(default=None, ge=0, le=100)


class LearningGoalResponse(BaseModel):
    id: UUID
    title: str
    goal_period: GoalPeriod
    target_date: date | None
    status: GoalStatus
    progress: int
    created_at: datetime
    updated_at: datetime


class PlannerDashboardResponse(BaseModel):
    today_events: list[StudentEventResponse]
    upcoming_deadlines: list[PlannerTaskResponse]
    pending_assignments: list[PlannerTaskResponse]
    active_goals: list[LearningGoalResponse]
    overdue_count: int
    completed_tasks_count: int
