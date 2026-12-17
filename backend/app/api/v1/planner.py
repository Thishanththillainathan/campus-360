from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.roadmap import (
    LearningGoal,
    LearningTask,
    RoadmapTask,
    StudentEvent,
    StudentTask,
    TaskCategory,
)
from app.models.user import User
from app.schemas.planner import (
    LearningGoalCreateRequest,
    LearningGoalResponse,
    LearningGoalUpdateRequest,
    PlannerDashboardResponse,
    PlannerTaskCreateRequest,
    PlannerTaskResponse,
    PlannerTaskUpdateRequest,
    StudentEventCreateRequest,
    StudentEventResponse,
    StudentEventUpdateRequest,
    TaskCategoryResponse,
)
from app.services.achievement_service import record_learning_activity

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

    cat_name = None
    if task.category_id is not None:
        cat = db.scalar(select(TaskCategory).where(TaskCategory.id == task.category_id))
        if cat is not None:
            cat_name = cat.name

    return PlannerTaskResponse(
        id=task.id,
        roadmap_task_id=task.roadmap_task_id,
        roadmap_task_title=linked_title,
        category_id=task.category_id,
        category_name=cat_name,
        task_kind=task.task_kind,
        subject=task.subject,
        title=task.title,
        notes=task.notes,
        due_date=task.due_date,
        priority=task.priority,  # type: ignore[arg-type]
        status=task.status,  # type: ignore[arg-type]
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def _list_tasks_impl(
    db: Session,
    current_user: User,
    task_kind: str | None = None,
    status_filter: str | None = None,
) -> list[PlannerTaskResponse]:
    stmt = select(StudentTask).where(StudentTask.user_id == current_user.id)
    if task_kind:
        stmt = stmt.where(StudentTask.task_kind == task_kind)
    if status_filter:
        stmt = stmt.where(StudentTask.status == status_filter)
    rows = db.scalars(
        stmt.order_by(StudentTask.due_date.asc().nulls_last(), StudentTask.created_at.desc())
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

    cats = {c.id: c.name for c in db.scalars(select(TaskCategory)).all()}

    return [
        PlannerTaskResponse(
            id=t.id,
            roadmap_task_id=t.roadmap_task_id,
            roadmap_task_title=titles_by_rt.get(t.roadmap_task_id) if t.roadmap_task_id else None,
            category_id=t.category_id,
            category_name=cats.get(t.category_id) if t.category_id else None,
            task_kind=t.task_kind,
            subject=t.subject,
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


def _create_task_impl(
    db: Session, current_user: User, payload: PlannerTaskCreateRequest
) -> PlannerTaskResponse:
    linked_title = _verify_roadmap_task_ownership(db, current_user, payload.roadmap_task_id)
    if payload.category_id is not None:
        cat = db.scalar(select(TaskCategory).where(TaskCategory.id == payload.category_id))
        if cat is None:
            raise HTTPException(status_code=404, detail="Task category not found.")

    task = StudentTask(
        user_id=current_user.id,
        roadmap_task_id=payload.roadmap_task_id,
        category_id=payload.category_id,
        task_kind=payload.task_kind,
        subject=payload.subject.strip() if payload.subject else None,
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


def _update_task_impl(
    db: Session, current_user: User, task_id: UUID, payload: PlannerTaskUpdateRequest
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

    was_done = task.status == "done"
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
    if payload.task_kind is not None:
        task.task_kind = payload.task_kind
    if "subject" in payload.model_fields_set:
        task.subject = payload.subject.strip() if payload.subject else None
    if "category_id" in payload.model_fields_set:
        task.category_id = payload.category_id

    db.commit()
    db.refresh(task)

    if not was_done and task.status == "done":
        record_learning_activity(
            db,
            user_id=current_user.id,
            points=10,
            reason=f"Completed planner task: {task.title}",
            reference_type="planner_task",
            reference_id=str(task.id),
            idempotency_key=f"plan_done:{task.id}",
        )

    return _to_response(db, task)


def _delete_task_impl(db: Session, current_user: User, task_id: UUID) -> dict:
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


# --- Module 06 Static Subroutes (registered before /{task_id}) ---

@router.get("/categories", response_model=list[TaskCategoryResponse])
def list_task_categories(db: Session = Depends(get_db)) -> list[TaskCategoryResponse]:
    rows = db.scalars(select(TaskCategory).order_by(TaskCategory.name)).all()
    return [TaskCategoryResponse(id=c.id, slug=c.slug, name=c.name) for c in rows]


@router.get("/events", response_model=list[StudentEventResponse])
def list_events(
    event_type: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StudentEventResponse]:
    stmt = select(StudentEvent).where(StudentEvent.user_id == current_user.id)
    if event_type:
        stmt = stmt.where(StudentEvent.event_type == event_type)
    rows = db.scalars(stmt.order_by(StudentEvent.start_at.asc())).all()
    return [
        StudentEventResponse(
            id=e.id,
            title=e.title,
            event_type=e.event_type,  # type: ignore[arg-type]
            start_at=e.start_at,
            end_at=e.end_at,
            description=e.description,
            created_at=e.created_at,
            updated_at=e.updated_at,
        )
        for e in rows
    ]


@router.post("/events", response_model=StudentEventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: StudentEventCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentEventResponse:
    if payload.end_at is not None and payload.end_at < payload.start_at:
        raise HTTPException(status_code=422, detail="Event end time must be after start time.")
    ev = StudentEvent(
        user_id=current_user.id,
        title=payload.title.strip(),
        event_type=payload.event_type,
        start_at=payload.start_at,
        end_at=payload.end_at,
        description=payload.description.strip() if payload.description else None,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return StudentEventResponse(
        id=ev.id,
        title=ev.title,
        event_type=ev.event_type,  # type: ignore[arg-type]
        start_at=ev.start_at,
        end_at=ev.end_at,
        description=ev.description,
        created_at=ev.created_at,
        updated_at=ev.updated_at,
    )


@router.patch("/events/{event_id}", response_model=StudentEventResponse)
def update_event(
    event_id: UUID,
    payload: StudentEventUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentEventResponse:
    ev = db.scalar(
        select(StudentEvent).where(
            StudentEvent.id == event_id,
            StudentEvent.user_id == current_user.id,
        )
    )
    if ev is None:
        raise HTTPException(status_code=404, detail="Event not found.")
    if payload.title is not None:
        ev.title = payload.title.strip()
    if payload.event_type is not None:
        ev.event_type = payload.event_type
    if payload.start_at is not None:
        ev.start_at = payload.start_at
    if "end_at" in payload.model_fields_set:
        ev.end_at = payload.end_at
    if "description" in payload.model_fields_set:
        ev.description = payload.description.strip() if payload.description else None
    if ev.end_at is not None and ev.end_at < ev.start_at:
        raise HTTPException(status_code=422, detail="Event end time must be after start time.")
    db.commit()
    db.refresh(ev)
    return StudentEventResponse(
        id=ev.id,
        title=ev.title,
        event_type=ev.event_type,  # type: ignore[arg-type]
        start_at=ev.start_at,
        end_at=ev.end_at,
        description=ev.description,
        created_at=ev.created_at,
        updated_at=ev.updated_at,
    )


@router.delete("/events/{event_id}")
def delete_event(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ev = db.scalar(
        select(StudentEvent).where(
            StudentEvent.id == event_id,
            StudentEvent.user_id == current_user.id,
        )
    )
    if ev is None:
        raise HTTPException(status_code=404, detail="Event not found.")
    db.delete(ev)
    db.commit()
    return {"message": "Event deleted"}


@router.get("/tasks", response_model=list[PlannerTaskResponse])
def list_tasks_v2(
    task_kind: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PlannerTaskResponse]:
    return _list_tasks_impl(db, current_user, task_kind=task_kind, status_filter=status_filter)


@router.post("/tasks", response_model=PlannerTaskResponse, status_code=status.HTTP_201_CREATED)
def create_task_v2(
    payload: PlannerTaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerTaskResponse:
    return _create_task_impl(db, current_user, payload)


@router.patch("/tasks/{task_id}", response_model=PlannerTaskResponse)
def update_task_v2(
    task_id: UUID,
    payload: PlannerTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerTaskResponse:
    return _update_task_impl(db, current_user, task_id, payload)


@router.delete("/tasks/{task_id}")
def delete_task_v2(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return _delete_task_impl(db, current_user, task_id)


@router.get("/goals", response_model=list[LearningGoalResponse])
def list_learning_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LearningGoalResponse]:
    rows = db.scalars(
        select(LearningGoal)
        .where(LearningGoal.user_id == current_user.id)
        .order_by(LearningGoal.target_date.asc().nulls_last(), LearningGoal.created_at.desc())
    ).all()
    return [
        LearningGoalResponse(
            id=g.id,
            title=g.title,
            goal_period=g.goal_period,  # type: ignore[arg-type]
            target_date=g.target_date,
            status=g.status,  # type: ignore[arg-type]
            progress=g.progress,
            created_at=g.created_at,
            updated_at=g.updated_at,
        )
        for g in rows
    ]


@router.post("/goals", response_model=LearningGoalResponse, status_code=status.HTTP_201_CREATED)
def create_learning_goal(
    payload: LearningGoalCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningGoalResponse:
    goal_status = "completed" if payload.progress >= 100 else "active"
    goal = LearningGoal(
        user_id=current_user.id,
        title=payload.title.strip(),
        goal_period=payload.goal_period,
        target_date=payload.target_date,
        status=goal_status,
        progress=payload.progress,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return LearningGoalResponse(
        id=goal.id,
        title=goal.title,
        goal_period=goal.goal_period,  # type: ignore[arg-type]
        target_date=goal.target_date,
        status=goal.status,  # type: ignore[arg-type]
        progress=goal.progress,
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )


@router.patch("/goals/{goal_id}", response_model=LearningGoalResponse)
def update_learning_goal(
    goal_id: UUID,
    payload: LearningGoalUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningGoalResponse:
    goal = db.scalar(
        select(LearningGoal).where(
            LearningGoal.id == goal_id,
            LearningGoal.user_id == current_user.id,
        )
    )
    if goal is None:
        raise HTTPException(status_code=404, detail="Learning goal not found.")

    was_completed = goal.status == "completed"
    if payload.title is not None:
        goal.title = payload.title.strip()
    if payload.goal_period is not None:
        goal.goal_period = payload.goal_period
    if "target_date" in payload.model_fields_set:
        goal.target_date = payload.target_date
    if payload.progress is not None:
        goal.progress = payload.progress
        if payload.progress >= 100 and payload.status is None:
            goal.status = "completed"
    if payload.status is not None:
        goal.status = payload.status
        if payload.status == "completed" and payload.progress is None:
            goal.progress = 100

    db.commit()
    db.refresh(goal)

    if not was_completed and goal.status == "completed":
        record_learning_activity(
            db,
            user_id=current_user.id,
            points=25,
            reason=f"Achieved learning goal: {goal.title}",
            reference_type="learning_goal",
            reference_id=str(goal.id),
            idempotency_key=f"goal_done:{goal.id}",
        )

    return LearningGoalResponse(
        id=goal.id,
        title=goal.title,
        goal_period=goal.goal_period,  # type: ignore[arg-type]
        target_date=goal.target_date,
        status=goal.status,  # type: ignore[arg-type]
        progress=goal.progress,
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )


@router.delete("/goals/{goal_id}")
def delete_learning_goal(
    goal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    goal = db.scalar(
        select(LearningGoal).where(
            LearningGoal.id == goal_id,
            LearningGoal.user_id == current_user.id,
        )
    )
    if goal is None:
        raise HTTPException(status_code=404, detail="Learning goal not found.")
    db.delete(goal)
    db.commit()
    return {"message": "Learning goal deleted"}


@router.get("/dashboard", response_model=PlannerDashboardResponse)
def get_planner_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerDashboardResponse:
    today = date.today()
    start_of_day = datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)
    end_of_day = datetime.combine(today, datetime.max.time(), tzinfo=timezone.utc)

    events = db.scalars(
        select(StudentEvent)
        .where(
            StudentEvent.user_id == current_user.id,
            StudentEvent.start_at >= start_of_day,
            StudentEvent.start_at <= end_of_day,
        )
        .order_by(StudentEvent.start_at.asc())
    ).all()
    all_tasks = _list_tasks_impl(db, current_user)
    upcoming = [t for t in all_tasks if t.status != "done" and t.due_date is not None and t.due_date >= today][:10]
    assignments = [t for t in all_tasks if t.task_kind == "assignment" and t.status != "done"]
    overdue_count = sum(1 for t in all_tasks if t.status != "done" and t.due_date is not None and t.due_date < today)
    completed_count = sum(1 for t in all_tasks if t.status == "done")

    goals = db.scalars(
        select(LearningGoal)
        .where(LearningGoal.user_id == current_user.id, LearningGoal.status == "active")
        .order_by(LearningGoal.target_date.asc().nulls_last())
    ).all()

    return PlannerDashboardResponse(
        today_events=[
            StudentEventResponse(
                id=e.id,
                title=e.title,
                event_type=e.event_type,  # type: ignore[arg-type]
                start_at=e.start_at,
                end_at=e.end_at,
                description=e.description,
                created_at=e.created_at,
                updated_at=e.updated_at,
            )
            for e in events
        ],
        upcoming_deadlines=upcoming,
        pending_assignments=assignments,
        active_goals=[
            LearningGoalResponse(
                id=g.id,
                title=g.title,
                goal_period=g.goal_period,  # type: ignore[arg-type]
                target_date=g.target_date,
                status=g.status,  # type: ignore[arg-type]
                progress=g.progress,
                created_at=g.created_at,
                updated_at=g.updated_at,
            )
            for g in goals
        ],
        overdue_count=overdue_count,
        completed_tasks_count=completed_count,
    )


# --- Backward-compatible Root Endpoints (/api/v1/planner) ---

@router.get("", response_model=list[PlannerTaskResponse])
def list_planner_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PlannerTaskResponse]:
    return _list_tasks_impl(db, current_user)


@router.post("", response_model=PlannerTaskResponse, status_code=status.HTTP_201_CREATED)
def create_planner_task(
    payload: PlannerTaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerTaskResponse:
    return _create_task_impl(db, current_user, payload)


@router.patch("/{task_id}", response_model=PlannerTaskResponse)
def update_planner_task(
    task_id: UUID,
    payload: PlannerTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlannerTaskResponse:
    return _update_task_impl(db, current_user, task_id, payload)


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
def delete_planner_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return _delete_task_impl(db, current_user, task_id)
