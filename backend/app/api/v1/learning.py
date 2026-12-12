from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.advanced_learning import LearningPreference, RevisionReview
from app.models.career import Skill
from app.models.user import User
from app.schemas.advanced_learning import (
    LearningPreferenceResponse,
    LearningPreferenceUpdateRequest,
    PersonalizedScheduleResponse,
    ScheduleSessionItem,
)
from app.services.roadmap_service import get_current_roadmap

router = APIRouter(prefix="/learning", tags=["learning"])

MODALITY_TASK_ORDER = {
    "reading": {"reading": 0, "practice": 1, "mini_project": 2},
    "hands_on": {"practice": 0, "mini_project": 1, "reading": 2},
    "project_first": {"mini_project": 0, "practice": 1, "reading": 2},
    "balanced": {"reading": 0, "practice": 1, "mini_project": 2},
}


def _get_or_create_prefs(db: Session, user: User) -> LearningPreference:
    prefs = db.scalar(select(LearningPreference).where(LearningPreference.user_id == user.id))
    if prefs is not None:
        return prefs
    prefs = LearningPreference(user_id=user.id)
    db.add(prefs)
    db.commit()
    db.refresh(prefs)
    return prefs


@router.get("/preferences", response_model=LearningPreferenceResponse)
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPreferenceResponse:
    prefs = _get_or_create_prefs(db, current_user)
    weekly_hours = current_user.profile.weekly_hours if current_user.profile else 10
    return LearningPreferenceResponse(
        preferred_modality=prefs.preferred_modality,  # type: ignore[arg-type]
        session_length_minutes=prefs.session_length_minutes,
        study_days=prefs.study_days_json,
        revision_interval_days=prefs.revision_interval_days,
        weekly_hours=weekly_hours,
    )


@router.put("/preferences", response_model=LearningPreferenceResponse)
def update_preferences(
    payload: LearningPreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPreferenceResponse:
    prefs = _get_or_create_prefs(db, current_user)
    prefs.preferred_modality = payload.preferred_modality
    prefs.session_length_minutes = payload.session_length_minutes
    prefs.study_days_json = payload.study_days
    prefs.revision_interval_days = payload.revision_interval_days
    db.commit()
    db.refresh(prefs)
    weekly_hours = current_user.profile.weekly_hours if current_user.profile else 10
    return LearningPreferenceResponse(
        preferred_modality=prefs.preferred_modality,  # type: ignore[arg-type]
        session_length_minutes=prefs.session_length_minutes,
        study_days=prefs.study_days_json,
        revision_interval_days=prefs.revision_interval_days,
        weekly_hours=weekly_hours,
    )


@router.get("/schedule", response_model=PersonalizedScheduleResponse)
def get_personalized_schedule(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PersonalizedScheduleResponse:
    prefs = _get_or_create_prefs(db, current_user)
    weekly_hours = current_user.profile.weekly_hours if current_user.profile else 10
    roadmap = get_current_roadmap(db, current_user)

    now = datetime.now(timezone.utc)
    due_revs = db.execute(
        select(RevisionReview, Skill)
        .join(Skill, Skill.id == RevisionReview.skill_id)
        .where(
            RevisionReview.user_id == current_user.id,
            RevisionReview.next_review_due <= now,
        )
        .order_by(RevisionReview.next_review_due.asc())
    ).all()

    modality_weights = MODALITY_TASK_ORDER.get(
        prefs.preferred_modality, MODALITY_TASK_ORDER["balanced"]
    )
    unlocked_tasks = [
        t
        for st in roadmap.stages
        for t in st.tasks
        if not t.is_completed and not t.is_locked
    ]
    unlocked_tasks.sort(
        key=lambda t: (
            -t.priority_score,
            modality_weights.get(t.task_type, 9),
            t.estimated_hours,
        )
    )

    total_budget_minutes = weekly_hours * 60
    session_len = prefs.session_length_minutes
    study_days = prefs.study_days_json or ["Monday", "Wednesday", "Friday"]

    sessions: list[ScheduleSessionItem] = []
    allocated = 0
    day_idx = 0

    for rev, skill in due_revs:
        if allocated + 30 > total_budget_minutes:
            break
        day = study_days[day_idx % len(study_days)]
        day_idx += 1
        allocated += 30
        sessions.append(
            ScheduleSessionItem(
                day=day,
                focus_type="revision_review",
                skill_slug=skill.slug,
                skill_name=skill.name,
                title=f"Spaced revision: {skill.name}",
                allocated_minutes=30,
                reason=f"Due for {prefs.revision_interval_days}-day retention review.",
            )
        )

    for task in unlocked_tasks:
        if allocated + session_len > total_budget_minutes:
            break
        day = study_days[day_idx % len(study_days)]
        day_idx += 1
        allocated += session_len
        sessions.append(
            ScheduleSessionItem(
                day=day,
                focus_type="roadmap_task",
                skill_slug=task.skill_slug,
                skill_name=task.skill_name,
                title=task.title,
                allocated_minutes=session_len,
                reason=f"Priority {task.priority_score:g} · unlocked · matches {prefs.preferred_modality} preference.",
            )
        )

    return PersonalizedScheduleResponse(
        weekly_hours=weekly_hours,
        session_length_minutes=session_len,
        preferred_modality=prefs.preferred_modality,
        sessions=sessions,
        due_revisions_count=len(due_revs),
    )


@router.post("/revisions/{skill_slug}/complete")
def complete_revision_review(
    skill_slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    skill = db.scalar(select(Skill).where(Skill.slug == skill_slug))
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found.")
    prefs = _get_or_create_prefs(db, current_user)
    now = datetime.now(timezone.utc)
    next_due = now + timedelta(days=prefs.revision_interval_days)

    rev = db.scalar(
        select(RevisionReview).where(
            RevisionReview.user_id == current_user.id,
            RevisionReview.skill_id == skill.id,
        )
    )
    if rev is None:
        rev = RevisionReview(
            user_id=current_user.id,
            skill_id=skill.id,
            last_reviewed_at=now,
            next_review_due=next_due,
            review_count=1,
        )
        db.add(rev)
    else:
        rev.last_reviewed_at = now
        rev.next_review_due = next_due
        rev.review_count += 1

    db.commit()
    return {
        "skill_slug": skill.slug,
        "review_count": rev.review_count,
        "next_review_due": next_due.isoformat(),
    }
