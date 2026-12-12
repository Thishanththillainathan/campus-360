from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.quiz import RecalculationDiffResponse


class RoadmapTaskResponse(BaseModel):
    id: UUID
    learning_task_id: UUID
    skill_slug: str
    skill_name: str
    title: str
    task_type: str
    description: str
    resource_url: str
    estimated_hours: int
    priority_score: float
    is_completed: bool
    completed_at: datetime | None
    is_locked: bool
    lock_reason: str | None


class RoadmapStageResponse(BaseModel):
    id: UUID
    stage_number: int
    title: str
    depth: int
    tasks: list[RoadmapTaskResponse]


class RoadmapResponse(BaseModel):
    career_slug: str
    career_title: str
    claimed_coverage: float
    evidenced_coverage: float
    total_tasks: int
    completed_tasks: int
    stages: list[RoadmapStageResponse]


class CompleteTaskResponse(BaseModel):
    task: RoadmapTaskResponse
    roadmap: RoadmapResponse
    diff: RecalculationDiffResponse


class ProgressSnapshotResponse(BaseModel):
    id: UUID
    claimed_coverage: float
    evidenced_coverage: float
    event_type: str
    event_summary: str
    diff_json: dict | None
    created_at: datetime
