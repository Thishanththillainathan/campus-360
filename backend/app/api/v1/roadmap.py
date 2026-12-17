from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.roadmap import CompleteTaskResponse, RoadmapResponse
from app.services.career_intelligence_service import recalculate_readiness_on_event
from app.services.roadmap_service import (
    complete_roadmap_task,
    generate_roadmap,
    get_current_roadmap,
)

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


@router.post("/generate", response_model=RoadmapResponse)
def post_generate_roadmap(
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapResponse:
    return generate_roadmap(db, current_user, career_slug, record_history=True)


@router.get("", response_model=RoadmapResponse)
def get_roadmap(
    career_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapResponse:
    return get_current_roadmap(db, current_user, career_slug)


@router.post("/tasks/{task_id}/complete", response_model=CompleteTaskResponse)
def post_complete_roadmap_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompleteTaskResponse:
    res = complete_roadmap_task(db, current_user, task_id)
    recalculate_readiness_on_event(db, current_user, "roadmap_task_completed")
    return res
