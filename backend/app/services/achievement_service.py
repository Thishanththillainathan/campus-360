"""Server-side points, streaks, and achievement evaluation engine."""

from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.achievements import (
    AchievementDefinition,
    PointTransaction,
    UserAchievement,
    UserPoints,
    UserStreak,
)
from app.models.advanced_learning import AssessmentSubmission
from app.models.assessment import QuizAttempt
from app.models.lab_and_placement import PlacementAttempt, ProjectSubmission
from app.models.passport import Certificate
from app.models.roadmap import LearningGoal, RoadmapTask
from app.models.student_projects import ProjectEvidence, StudentProject
from app.models.teams import TeamMember


def _get_or_create_user_points(db: Session, user_id: UUID) -> UserPoints:
    row = db.scalar(select(UserPoints).where(UserPoints.user_id == user_id))
    if row is None:
        row = UserPoints(user_id=user_id, total_points=0)
        db.add(row)
        db.flush()
    return row


def _get_or_create_streak(db: Session, user_id: UUID) -> UserStreak:
    row = db.scalar(select(UserStreak).where(UserStreak.user_id == user_id))
    if row is None:
        row = UserStreak(user_id=user_id, current_streak=0, longest_streak=0, last_activity_date=None)
        db.add(row)
        db.flush()
    return row


def award_points(
    db: Session,
    *,
    user_id: UUID,
    points: int,
    reason: str,
    reference_type: str | None = None,
    reference_id: str | None = None,
    idempotency_key: str | None = None,
) -> bool:
    """Award points server-side with idempotency protection."""
    if points <= 0:
        return False

    if idempotency_key:
        existing = db.scalar(
            select(PointTransaction.id).where(PointTransaction.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return False

    tx = PointTransaction(
        user_id=user_id,
        points=points,
        reason=reason[:200],
        reference_type=reference_type,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
    )
    db.add(tx)
    bal = _get_or_create_user_points(db, user_id)
    bal.total_points = int(bal.total_points or 0) + int(points)
    db.flush()
    return True


def update_streak(
    db: Session,
    *,
    user_id: UUID,
    activity_date: date | None = None,
) -> UserStreak:
    """Update a student's daily activity streak deterministically."""
    today = activity_date or datetime.now(timezone.utc).date()
    streak = _get_or_create_streak(db, user_id)

    if streak.last_activity_date == today:
        return streak

    if streak.last_activity_date == (today - timedelta(days=1)):
        streak.current_streak = int(streak.current_streak or 0) + 1
    else:
        streak.current_streak = 1

    streak.longest_streak = max(int(streak.longest_streak or 0), streak.current_streak)
    streak.last_activity_date = today
    db.flush()
    return streak


def _compute_user_criteria_counts(db: Session, user_id: UUID) -> dict[str, int]:
    quiz_count = (
        db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user_id)) or 0
    )
    assess_count = (
        db.scalar(
            select(func.count(AssessmentSubmission.id)).where(AssessmentSubmission.user_id == user_id)
        )
        or 0
    )
    quizzes_passed = (
        db.scalar(
            select(func.count(QuizAttempt.id)).where(
                QuizAttempt.user_id == user_id, QuizAttempt.passed.is_(True)
            )
        )
        or 0
    )
    student_proj_count = (
        db.scalar(select(func.count(StudentProject.id)).where(StudentProject.user_id == user_id))
        or 0
    )
    lab_sub_count = (
        db.scalar(
            select(func.count(ProjectSubmission.id)).where(ProjectSubmission.user_id == user_id)
        )
        or 0
    )
    approved_ev_count = (
        db.scalar(
            select(func.count(ProjectEvidence.id))
            .join(StudentProject, StudentProject.id == ProjectEvidence.project_id)
            .where(StudentProject.user_id == user_id, ProjectEvidence.status == "approved")
        )
        or 0
    )
    verified_lab_count = (
        db.scalar(
            select(func.count(ProjectSubmission.id)).where(
                ProjectSubmission.user_id == user_id, ProjectSubmission.status == "verified"
            )
        )
        or 0
    )
    cert_count = (
        db.scalar(select(func.count(Certificate.id)).where(Certificate.user_id == user_id)) or 0
    )
    roadmap_done = (
        db.scalar(
            select(func.count(RoadmapTask.id)).where(
                RoadmapTask.user_id == user_id, RoadmapTask.is_completed.is_(True)
            )
        )
        or 0
    )
    goals_done = (
        db.scalar(
            select(func.count(LearningGoal.id)).where(
                LearningGoal.user_id == user_id, LearningGoal.status == "completed"
            )
        )
        or 0
    )
    placement_done = (
        db.scalar(
            select(func.count(PlacementAttempt.id)).where(
                PlacementAttempt.user_id == user_id,
                PlacementAttempt.completed_at.is_not(None),
            )
        )
        or 0
    )
    teams_joined = (
        db.scalar(select(func.count(TeamMember.id)).where(TeamMember.user_id == user_id)) or 0
    )
    streak_row = db.scalar(select(UserStreak).where(UserStreak.user_id == user_id))
    longest_streak = int(streak_row.longest_streak) if streak_row else 0

    return {
        "assessments_completed": int(quiz_count) + int(assess_count),
        "quizzes_passed": int(quizzes_passed),
        "projects_submitted": int(student_proj_count) + int(lab_sub_count),
        "projects_verified": int(approved_ev_count) + int(verified_lab_count),
        "certificates_added": int(cert_count),
        "milestones_completed": int(roadmap_done) + int(goals_done),
        "streak_days": longest_streak,
        "placement_tests_completed": int(placement_done),
        "teams_joined": int(teams_joined),
    }


def evaluate_achievements(db: Session, *, user_id: UUID) -> list[AchievementDefinition]:
    """Check and award any newly satisfied achievement definitions for `user_id`."""
    definitions = db.scalars(select(AchievementDefinition)).all()
    if not definitions:
        return []

    already_earned_ids = set(
        db.scalars(
            select(UserAchievement.achievement_id).where(UserAchievement.user_id == user_id)
        ).all()
    )
    counts = _compute_user_criteria_counts(db, user_id)

    newly_earned: list[AchievementDefinition] = []
    for defn in definitions:
        if defn.id in already_earned_ids:
            continue
        current_val = counts.get(defn.criteria_type, 0)
        if current_val >= defn.criteria_threshold:
            db.add(UserAchievement(user_id=user_id, achievement_id=defn.id))
            db.flush()
            if defn.points > 0:
                award_points(
                    db,
                    user_id=user_id,
                    points=defn.points,
                    reason=f"Earned badge: {defn.name}",
                    reference_type="achievement",
                    reference_id=str(defn.id),
                    idempotency_key=f"ach:{user_id}:{defn.slug}",
                )
            newly_earned.append(defn)

    return newly_earned


def record_learning_activity(
    db: Session,
    *,
    user_id: UUID,
    points: int,
    reason: str,
    reference_type: str | None = None,
    reference_id: str | None = None,
    idempotency_key: str | None = None,
    commit: bool = True,
) -> list[AchievementDefinition]:
    """Record a valid student learning activity: update streak, award points, evaluate badges."""
    update_streak(db, user_id=user_id)
    award_points(
        db,
        user_id=user_id,
        points=points,
        reason=reason,
        reference_type=reference_type,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
    )
    earned = evaluate_achievements(db, user_id=user_id)
    if commit:
        db.commit()
    return earned
