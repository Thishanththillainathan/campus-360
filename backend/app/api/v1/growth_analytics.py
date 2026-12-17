"""API routes for Module 12: Advanced Student Growth Analytics."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.achievements import AchievementDefinition, PointTransaction, UserAchievement, UserPoints, UserStreak
from app.models.advanced_learning import AssessmentSubmission
from app.models.assessment import QuizAttempt
from app.models.campus_and_learning import LearningMilestone, MockInterviewSession
from app.models.career import Skill
from app.models.credentials import CareerReadinessSnapshot
from app.models.lab_and_placement import CodingPracticeLog, PlacementAttempt, PreparationTask
from app.models.opportunities import OpportunityApplication, OpportunityBookmark
from app.models.passport import Certificate
from app.models.roadmap import LearningGoal, ProgressHistory, StudentTask
from app.models.student_projects import ProjectEvidence, StudentProject
from app.models.user import User

router = APIRouter(prefix="/growth-analytics", tags=["growth-analytics"])


@router.get("/me")
def get_my_growth_analytics(
    period: str = Query(default="weekly", pattern="^(weekly|monthly)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    today = date.today()
    days = 7 if period == "weekly" else 30
    cur_start = now - timedelta(days=days)
    prev_start = now - timedelta(days=days * 2)

    # 1. Skill & Readiness Timeline (actual persisted history)
    progress_rows = db.scalars(
        select(ProgressHistory)
        .where(ProgressHistory.user_id == current_user.id)
        .order_by(ProgressHistory.created_at.asc())
        .limit(40)
    ).all()
    readiness_rows = db.scalars(
        select(CareerReadinessSnapshot)
        .where(CareerReadinessSnapshot.user_id == current_user.id)
        .order_by(CareerReadinessSnapshot.created_at.asc())
        .limit(40)
    ).all()
    skill_growth_timeline = [
        {
            "date": r.created_at.isoformat(),
            "evidenced_coverage": r.evidenced_coverage,
            "claimed_coverage": r.claimed_coverage,
            "trigger": r.event_type,
        }
        for r in progress_rows
    ]
    readiness_timeline = [
        {
            "date": r.created_at.isoformat(),
            "total_score": r.total_score,
            "verified_skills_score": r.verified_skills_score,
            "assessments_score": r.assessments_score,
            "projects_score": r.projects_score,
            "trigger": r.trigger_source,
        }
        for r in readiness_rows
    ]

    # 2. Assessment Performance Trends
    quiz_rows = db.execute(
        select(QuizAttempt, Skill)
        .join(Skill, Skill.id == QuizAttempt.skill_id)
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.created_at.asc())
        .limit(50)
    ).all()
    sub_rows = db.execute(
        select(AssessmentSubmission, Skill)
        .join(Skill, Skill.id == AssessmentSubmission.skill_id)
        .where(AssessmentSubmission.user_id == current_user.id)
        .order_by(AssessmentSubmission.created_at.asc())
        .limit(50)
    ).all()
    assessment_trends = [
        {
            "date": qa.created_at.isoformat(),
            "skill_name": sk.name,
            "score": qa.score_percent,
            "passed": qa.passed,
            "kind": "skill_quiz",
        }
        for qa, sk in quiz_rows
    ] + [
        {
            "date": sub.created_at.isoformat(),
            "skill_name": sk.name,
            "score": sub.score_percent,
            "passed": sub.passed,
            "kind": "discipline_assessment",
        }
        for sub, sk in sub_rows
    ]
    assessment_trends.sort(key=lambda x: x["date"])

    # 3. Learning Consistency, Streaks & Points delta
    streak = db.scalar(select(UserStreak).where(UserStreak.user_id == current_user.id))
    user_pts = db.scalar(select(UserPoints).where(UserPoints.user_id == current_user.id))
    txs = db.scalars(
        select(PointTransaction)
        .where(PointTransaction.user_id == current_user.id)
        .order_by(PointTransaction.created_at.desc())
    ).all()

    pts_current = sum(t.points for t in txs if t.created_at.astimezone(timezone.utc) >= cur_start)
    pts_previous = sum(
        t.points
        for t in txs
        if prev_start <= t.created_at.astimezone(timezone.utc) < cur_start
    )

    # 4. Projects & Certificates
    projects = db.scalars(
        select(StudentProject).where(StudentProject.user_id == current_user.id)
    ).all()
    ev_rows = db.scalars(
        select(ProjectEvidence)
        .join(StudentProject, StudentProject.id == ProjectEvidence.project_id)
        .where(StudentProject.user_id == current_user.id)
    ).all()
    certs = db.scalars(select(Certificate).where(Certificate.user_id == current_user.id)).all()

    # 5. Achievements
    earned_ach = db.execute(
        select(UserAchievement, AchievementDefinition)
        .join(AchievementDefinition, AchievementDefinition.id == UserAchievement.achievement_id)
        .where(UserAchievement.user_id == current_user.id)
        .order_by(UserAchievement.earned_at.desc())
    ).all()

    # 6. Opportunity Funnel
    bookmarks_count = len(
        db.scalars(select(OpportunityBookmark).where(OpportunityBookmark.user_id == current_user.id)).all()
    )
    apps = db.scalars(
        select(OpportunityApplication).where(OpportunityApplication.user_id == current_user.id)
    ).all()
    opp_by_status: dict[str, int] = {}
    for a in apps:
        opp_by_status[a.status] = opp_by_status.get(a.status, 0) + 1

    # 7. Placement Progress
    placement_attempts = db.scalars(
        select(PlacementAttempt)
        .where(PlacementAttempt.user_id == current_user.id, PlacementAttempt.score.is_not(None))
        .order_by(PlacementAttempt.started_at.asc())
    ).all()
    coding_logs = db.scalars(
        select(CodingPracticeLog).where(CodingPracticeLog.user_id == current_user.id)
    ).all()
    prep_tasks = db.scalars(
        select(PreparationTask).where(PreparationTask.user_id == current_user.id)
    ).all()
    mock_interviews = db.scalars(
        select(MockInterviewSession).where(MockInterviewSession.user_id == current_user.id)
    ).all()

    # 8. Goals & Tasks Statistics
    goals = db.scalars(select(LearningGoal).where(LearningGoal.user_id == current_user.id)).all()
    tasks = db.scalars(select(StudentTask).where(StudentTask.user_id == current_user.id)).all()
    milestones = db.scalars(
        select(LearningMilestone).where(LearningMilestone.user_id == current_user.id)
    ).all()

    done_tasks = [t for t in tasks if t.status == "done"]
    overdue_tasks = [t for t in tasks if t.status != "done" and t.due_date and t.due_date < today]
    assess_current = sum(
        1 for a in assessment_trends if datetime.fromisoformat(a["date"]).astimezone(timezone.utc) >= cur_start
    )
    assess_prev = sum(
        1
        for a in assessment_trends
        if prev_start <= datetime.fromisoformat(a["date"]).astimezone(timezone.utc) < cur_start
    )

    return {
        "period": period,
        "summary": {
            "total_points": user_pts.total_points if user_pts else 0,
            "current_streak": streak.current_streak if streak else 0,
            "longest_streak": streak.longest_streak if streak else 0,
            "last_activity_date": streak.last_activity_date.isoformat() if (streak and streak.last_activity_date) else None,
            "achievements_earned": len(earned_ach),
            "projects_count": len(projects),
            "approved_evidences_count": sum(1 for e in ev_rows if e.status == "approved"),
            "verified_certificates_count": sum(1 for c in certs if c.verification_status == "verified"),
        },
        "period_comparison": {
            "window_days": days,
            "points_current": pts_current,
            "points_previous": pts_previous,
            "points_delta": pts_current - pts_previous,
            "assessments_current": assess_current,
            "assessments_previous": assess_prev,
            "assessments_delta": assess_current - assess_prev,
        },
        "skill_growth_timeline": skill_growth_timeline,
        "readiness_timeline": readiness_timeline,
        "assessment_trends": assessment_trends,
        "achievement_history": [
            {
                "name": ad.name,
                "category": ad.category,
                "points": ad.points,
                "earned_at": ua.earned_at.isoformat(),
            }
            for ua, ad in earned_ach
        ],
        "opportunity_analytics": {
            "bookmarked": bookmarks_count,
            "applications_total": len(apps),
            "by_status": opp_by_status,
        },
        "placement_progress": {
            "mock_tests_completed": len(placement_attempts),
            "best_mock_score": max((float(a.score or 0) for a in placement_attempts), default=0.0),
            "mock_score_history": [
                {"date": a.started_at.isoformat(), "score": a.score} for a in placement_attempts
            ],
            "coding_problems_logged": len(coding_logs),
            "prep_tasks_completed": sum(1 for t in prep_tasks if t.status == "completed"),
            "prep_tasks_total": len(prep_tasks),
            "mock_interviews_count": len(mock_interviews),
        },
        "goal_and_task_stats": {
            "goals_total": len(goals),
            "goals_completed": sum(1 for g in goals if g.status == "completed"),
            "milestones_total": len(milestones),
            "milestones_completed": sum(1 for m in milestones if m.status == "completed"),
            "tasks_total": len(tasks),
            "tasks_completed": len(done_tasks),
            "tasks_overdue": len(overdue_tasks),
            "task_completion_rate": round((len(done_tasks) / len(tasks)) * 100.0, 1) if tasks else 0.0,
        },
    }
