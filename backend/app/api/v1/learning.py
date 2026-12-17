from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.engine.competency import QUIZ_PASS_THRESHOLD
from app.models.advanced_learning import (
    AssessmentSubmission,
    LearningPreference,
    RevisionReview,
)
from app.models.assessment import QuizAttempt, StudentSkill
from app.models.campus_and_learning import (
    LearningMilestone,
    LearningResource,
    LearningResourceBookmark,
)
from app.models.career import Skill
from app.models.roadmap import RoadmapTask
from app.models.user import User
from app.services.achievement_service import record_learning_activity
from app.services.credential_service import issue_or_get_credential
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


# --- Module 14: Advanced Learning Experience (Resources, Bookmarks, Verified Milestones, Progress Report) ---

CONTENT_ADMIN_ROLES = ("admin", "super_admin", "institution_admin", "campus_admin", "faculty", "mentor")


class LearningResourceCreateRequest(BaseModel):
    skill_slug: str | None = None
    title: str = Field(..., min_length=3, max_length=200)
    resource_type: str = Field(default="article", max_length=32)
    url: str = Field(..., min_length=8, max_length=500)
    provider: str = Field(default="CAMPUS 360 Curated", max_length=120)
    difficulty: str = Field(default="intermediate", max_length=24)
    estimated_minutes: int = Field(default=45, ge=5, le=1200)
    description: str = Field(default="", max_length=1000)


class LearningMilestoneCreateRequest(BaseModel):
    skill_slug: str | None = None
    career_slug: str | None = None
    title: str = Field(..., min_length=3, max_length=200)
    target_date: date | None = None


class LearningMilestoneUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed)$")


@router.get("/resources")
def list_learning_resources(
    skill_slug: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    q: str | None = Query(default=None),
    bookmarked_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(LearningResource, Skill)
        .outerjoin(Skill, Skill.id == LearningResource.skill_id)
        .where(LearningResource.is_active.is_(True))
        .order_by(LearningResource.created_at.desc())
    )
    if resource_type:
        stmt = stmt.where(LearningResource.resource_type == resource_type)
    if difficulty:
        stmt = stmt.where(LearningResource.difficulty == difficulty)
    if skill_slug:
        stmt = stmt.where(Skill.slug == skill_slug)

    rows = db.execute(stmt).all()
    bookmarked_ids = set(
        db.scalars(
            select(LearningResourceBookmark.resource_id).where(
                LearningResourceBookmark.user_id == current_user.id
            )
        ).all()
    )
    q_lower = q.strip().lower() if q else None
    result = []
    for res, sk in rows:
        is_bm = res.id in bookmarked_ids
        if bookmarked_only and not is_bm:
            continue
        if q_lower and q_lower not in res.title.lower() and q_lower not in res.description.lower() and (
            not sk or q_lower not in sk.name.lower()
        ):
            continue
        result.append(
            {
                "id": str(res.id),
                "title": res.title,
                "resource_type": res.resource_type,
                "url": res.url,
                "provider": res.provider,
                "difficulty": res.difficulty,
                "estimated_minutes": res.estimated_minutes,
                "description": res.description,
                "skill_slug": sk.slug if sk else None,
                "skill_name": sk.name if sk else None,
                "is_bookmarked": is_bm,
            }
        )
    return result


@router.post("/resources", status_code=status.HTTP_201_CREATED)
def create_learning_resource(
    payload: LearningResourceCreateRequest,
    actor: User = Depends(require_roles(*CONTENT_ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    skill_id = None
    if payload.skill_slug:
        sk = db.scalar(select(Skill).where(Skill.slug == payload.skill_slug))
        if sk is None:
            raise HTTPException(status_code=404, detail="Skill slug not found.")
        skill_id = sk.id

    res = LearningResource(
        skill_id=skill_id,
        title=payload.title.strip(),
        resource_type=payload.resource_type.strip(),
        url=payload.url.strip(),
        provider=payload.provider.strip(),
        difficulty=payload.difficulty.strip(),
        estimated_minutes=payload.estimated_minutes,
        description=payload.description.strip(),
        created_by=actor.id,
        is_active=True,
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return {"id": str(res.id), "title": res.title, "url": res.url}


@router.post("/resources/{resource_id}/bookmark", status_code=status.HTTP_201_CREATED)
def bookmark_learning_resource(
    resource_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    res = db.scalar(select(LearningResource).where(LearningResource.id == resource_id))
    if res is None:
        raise HTTPException(status_code=404, detail="Learning resource not found.")
    existing = db.scalar(
        select(LearningResourceBookmark).where(
            LearningResourceBookmark.user_id == current_user.id,
            LearningResourceBookmark.resource_id == resource_id,
        )
    )
    if existing is None:
        db.add(LearningResourceBookmark(user_id=current_user.id, resource_id=resource_id))
        db.commit()
    return {"resource_id": str(resource_id), "bookmarked": True}


@router.delete("/resources/{resource_id}/bookmark")
def unbookmark_learning_resource(
    resource_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    bm = db.scalar(
        select(LearningResourceBookmark).where(
            LearningResourceBookmark.user_id == current_user.id,
            LearningResourceBookmark.resource_id == resource_id,
        )
    )
    if bm is not None:
        db.delete(bm)
        db.commit()
    return {"resource_id": str(resource_id), "bookmarked": False}


@router.get("/milestones")
def list_learning_milestones(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(LearningMilestone, Skill)
        .outerjoin(Skill, Skill.id == LearningMilestone.skill_id)
        .where(LearningMilestone.user_id == current_user.id)
        .order_by(LearningMilestone.created_at.desc())
    ).all()
    return [
        {
            "id": str(m.id),
            "title": m.title,
            "skill_slug": s.slug if s else None,
            "skill_name": s.name if s else None,
            "career_slug": m.career_slug,
            "target_date": m.target_date.isoformat() if m.target_date else None,
            "status": m.status,
            "verified_by_assessment": m.verified_by_assessment,
            "credential_id": str(m.credential_id) if m.credential_id else None,
            "completed_at": m.completed_at.isoformat() if m.completed_at else None,
        }
        for m, s in rows
    ]


@router.post("/milestones", status_code=status.HTTP_201_CREATED)
def create_learning_milestone(
    payload: LearningMilestoneCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    skill_id = None
    if payload.skill_slug:
        sk = db.scalar(select(Skill).where(Skill.slug == payload.skill_slug))
        if sk is None:
            raise HTTPException(status_code=404, detail="Skill slug not found.")
        skill_id = sk.id

    ms = LearningMilestone(
        user_id=current_user.id,
        skill_id=skill_id,
        career_slug=payload.career_slug or (current_user.profile.target_career_slug if current_user.profile else None),
        title=payload.title.strip(),
        target_date=payload.target_date,
        status="pending",
    )
    db.add(ms)
    db.commit()
    db.refresh(ms)
    return {
        "id": str(ms.id),
        "title": ms.title,
        "status": ms.status,
        "verified_by_assessment": ms.verified_by_assessment,
    }


@router.patch("/milestones/{milestone_id}")
def update_learning_milestone(
    milestone_id: UUID,
    payload: LearningMilestoneUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ms = db.scalar(
        select(LearningMilestone).where(
            LearningMilestone.id == milestone_id,
            LearningMilestone.user_id == current_user.id,
        )
    )
    if ms is None:
        raise HTTPException(status_code=404, detail="Learning milestone not found.")

    ms.status = payload.status
    cred_code = None
    notice = "Milestone updated."

    if payload.status == "completed":
        ms.completed_at = datetime.now(timezone.utc)
        # Strict rule: ONLY issue verified completion credential if skill assessment/quiz was genuinely passed!
        passed = False
        if ms.skill_id is not None:
            best_quiz = db.scalar(
                select(func.max(QuizAttempt.score_percent)).where(
                    QuizAttempt.user_id == current_user.id,
                    QuizAttempt.skill_id == ms.skill_id,
                )
            )
            passed_sub = db.scalar(
                select(AssessmentSubmission.id).where(
                    AssessmentSubmission.user_id == current_user.id,
                    AssessmentSubmission.skill_id == ms.skill_id,
                    AssessmentSubmission.passed.is_(True),
                )
            )
            passed = (best_quiz is not None and float(best_quiz) >= QUIZ_PASS_THRESHOLD) or (passed_sub is not None)

        if passed:
            ms.verified_by_assessment = True
            cred = issue_or_get_credential(
                db,
                user_id=current_user.id,
                credential_type="learning_milestone",
                reference_id=ms.id,
                title=f"Verified Learning Completion: {ms.title}",
                issuer_name="CAMPUS 360 Competency Board",
                description="Earned after passing linked skill verification assessment.",
                initial_status="verified",
                actor_user_id=current_user.id,
            )
            ms.credential_id = cred.id
            cred_code = cred.credential_code
            notice = "Milestone completed and verified completion credential issued."
        else:
            ms.verified_by_assessment = False
            notice = "Milestone marked completed. Pass the linked skill quiz (>= 70%) to unlock a verified completion credential."

        db.commit()
        record_learning_activity(
            db,
            user_id=current_user.id,
            points=25,
            reason=f"Completed learning milestone: {ms.title}",
            reference_type="learning_milestone",
            reference_id=str(ms.id),
            idempotency_key=f"milestone:{ms.id}",
        )
    else:
        db.commit()

    return {
        "id": str(ms.id),
        "status": ms.status,
        "verified_by_assessment": ms.verified_by_assessment,
        "credential_code": cred_code,
        "notice": notice,
    }


@router.get("/progress-report")
def get_learning_progress_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    roadmap_total = int(
        db.scalar(select(func.count(RoadmapTask.id)).where(RoadmapTask.user_id == current_user.id)) or 0
    )
    roadmap_done = int(
        db.scalar(
            select(func.count(RoadmapTask.id)).where(
                RoadmapTask.user_id == current_user.id,
                RoadmapTask.is_completed.is_(True),
            )
        )
        or 0
    )
    milestones = db.scalars(
        select(LearningMilestone).where(LearningMilestone.user_id == current_user.id)
    ).all()
    bookmarks_count = int(
        db.scalar(
            select(func.count(LearningResourceBookmark.id)).where(
                LearningResourceBookmark.user_id == current_user.id
            )
        )
        or 0
    )
    passed_quizzes = int(
        db.scalar(
            select(func.count(func.distinct(QuizAttempt.skill_id))).where(
                QuizAttempt.user_id == current_user.id,
                QuizAttempt.score_percent >= QUIZ_PASS_THRESHOLD,
            )
        )
        or 0
    )
    tracked_skills = int(
        db.scalar(select(func.count(StudentSkill.id)).where(StudentSkill.user_id == current_user.id)) or 0
    )
    due_revs = int(
        db.scalar(
            select(func.count(RevisionReview.id)).where(
                RevisionReview.user_id == current_user.id,
                RevisionReview.next_review_due <= datetime.now(timezone.utc),
            )
        )
        or 0
    )
    return {
        "roadmap_tasks_total": roadmap_total,
        "roadmap_tasks_completed": roadmap_done,
        "milestones_total": len(milestones),
        "milestones_completed": sum(1 for m in milestones if m.status == "completed"),
        "milestones_verified": sum(1 for m in milestones if m.verified_by_assessment),
        "bookmarked_resources_count": bookmarks_count,
        "passed_skill_quizzes_count": passed_quizzes,
        "tracked_skills_count": tracked_skills,
        "due_revisions_count": due_revs,
    }
