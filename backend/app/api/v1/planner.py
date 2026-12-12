from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.roadmap import LearningTask, RoadmapTask, StudentTask
from app.models.user import User
from app.schemas.planner import (
    PlannerTaskCreateRequest,
    PlannerTaskResponse,
    PlannerTaskUpdateRequest,
)

router = APIRouter(prefix="/planner", tags=["planner"])


def _verify_roadmap_task_ownership(
    db: Session,
    user: User,
    roadmap_task_id: UUID | None,
) -> str | None:
    if roadmap_task_id is None:
        return None
    row = db.execute(
        select(RoadmapTask, LearningTask)
        .join(LearningTask, LearningTask.id == RoadmapTask.learning_task_id)
        .where(
            RoadmapTask.id == roadmap_task_id,
            RoadmapTask.user_id == user.id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Linked roadmap task not found.",
        )
    return row[1].title


def _to_response(db: Session, task: StudentTask) -> PlannerTaskResponse:
    linked_title = None
    if task.roadmap_task_id is not None:
        lt = db.scalar(
            select(LearningTask)
            .join(RoadmapTask, RoadmapTask.learning_task_id == LearningTask.id)
            .where(RoadmapTask.id == task.roadmap_task_id)
        )
        if lt is not None:
            linked_title = lt.title

    return PlannerTaskResponse(
        id=task.id,
        roadmap_task_id=task.roadmap_task_id,
        roadmap_task_title=linked_title,
        title=task.title,
        notes=task.notes,
        due_date=task.due_date,
        priority=task.priority,  # type: ignore[arg-type]
        status=task.status,  # type: ignore[arg-type]
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("", response_model=list[PlannerTaskResponse])
def list_planner_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PlannerTaskResponse]:
    rows = db.scalars(
        select(StudentTask)
        .where(StudentTask.user_id == current_user.id)
        .order_by(StudentTask.due_date.asc().nulls_last(), StudentTask.created_at.desc())
    ).all()

    roadmap_ids = {t.roadmap_task_id for t in rows if t.roadmap_task_id is not None}
    titles_by_rt: dict[UUID, str] = {}
    if roadmap_ids:
        linked = db.execute(
            select(RoadmapTask.id, LearningTask.title)
            .join(LearningTask, LearningTask.id == RoadmapTask.learning_task_id)
            .where(RoadmapTask.id.in_(roadmap_ids))
        ).all()
        titles_by_rt = {rt_id: title for rt_id, title in linked}

    return [
        PlannerTaskResponse(
            id=t.id,
            roadmap_task_id=t.roadmap_task_id,
            roadmap_task_title=titles_by_rt.get(t.roadmap_task_id) if t.roadmap_task_id else None,
            title=t.title,
            notes=t.notes,
            due_date=t.due_date,
            priority=t.priority,  # type: ignore[arg-type]
            status=t.status,  # type: ignore[arg-type]
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in rows
    ]


@router.post("", response_model=PlannerTaskResponse, status_code=status.HTTP_201_CREATED)
def create_planner_task(
    payload: PlannerTaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerTaskResponse:
    linked_title = _verify_roadmap_task_ownership(db, current_user, payload.roadmap_task_id)
    task = StudentTask(
        user_id=current_user.id,
        roadmap_task_id=payload.roadmap_task_id,
        title=payload.title,
        notes=payload.notes.strip() if payload.notes else None,
        due_date=payload.due_date,
        priority=payload.priority,
        status=payload.status,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    resp = _to_response(db, task)
    if linked_title:
        resp.roadmap_task_title = linked_title
    return resp


@router.patch("/{task_id}", response_model=PlannerTaskResponse)
def update_planner_task(
    task_id: UUID,
    payload: PlannerTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerTaskResponse:
    task = db.scalar(
        select(StudentTask).where(
            StudentTask.id == task_id,
            StudentTask.user_id == current_user.id,
        )
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner task not found.",
        )

    if "roadmap_task_id" in payload.model_fields_set:
        _verify_roadmap_task_ownership(db, current_user, payload.roadmap_task_id)
        task.roadmap_task_id = payload.roadmap_task_id
    if payload.title is not None:
        task.title = payload.title
    if "notes" in payload.model_fields_set:
        task.notes = payload.notes.strip() if payload.notes else None
    if "due_date" in payload.model_fields_set:
        task.due_date = payload.due_date
    if payload.priority is not None:
        task.priority = payload.priority
    if payload.status is not None:
        task.status = payload.status

    db.commit()
    db.refresh(task)
    return _to_response(db, task)


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
def delete_planner_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    task = db.scalar(
        select(StudentTask).where(
            StudentTask.id == task_id,
            StudentTask.user_id == current_user.id,
        )
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner task not found.",
        )
    db.delete(task)
    db.commit()
    return {"message": "Planner task deleted"}
