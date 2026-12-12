from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.assessment import QuizAttempt, SkillEvidence
from app.models.career import CareerPath, Skill
from app.models.governance import Cohort, CohortMembership
from app.models.lab_and_placement import ProjectSubmission
from app.models.roadmap import RoadmapTask
from app.models.taxonomy import EducationDomain
from app.models.user import User
from app.services.analysis_service import run_gap_analysis_for_user

router = APIRouter(prefix="/analytics", tags=["analytics"])

INST_ANALYTICS_ROLES = ("faculty", "dept_admin", "institution_admin", "admin", "super_admin")


@router.get("/student")
def get_student_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    _, analysis, _ = run_gap_analysis_for_user(db, current_user)
    quiz_attempts = db.scalars(
        select(QuizAttempt).where(QuizAttempt.user_id == current_user.id)
    ).all()
    passed_quizzes = sum(1 for a in quiz_attempts if a.passed)
    roadmap_total = db.scalar(
        select(func.count(RoadmapTask.id)).where(RoadmapTask.user_id == current_user.id)
    ) or 0
    roadmap_done = db.scalar(
        select(func.count(RoadmapTask.id)).where(
            RoadmapTask.user_id == current_user.id, RoadmapTask.is_completed.is_(True)
        )
    ) or 0
    project_subs = db.scalar(
        select(func.count(ProjectSubmission.id)).where(ProjectSubmission.user_id == current_user.id)
    ) or 0
    verified_projects = db.scalar(
        select(func.count(ProjectSubmission.id)).where(
            ProjectSubmission.user_id == current_user.id, ProjectSubmission.status == "verified"
        )
    ) or 0

    avg_confidence = (
        round(sum(s.confidence for s in analysis.skills) / len(analysis.skills), 2)
        if analysis.skills
        else 0.0
    )

    return {
        "claimed_coverage": analysis.claimed_coverage,
        "evidenced_coverage": analysis.evidenced_coverage,
        "average_confidence": avg_confidence,
        "quiz_attempts": len(quiz_attempts),
        "quiz_pass_rate": round((passed_quizzes / len(quiz_attempts)) * 100.0, 1)
        if quiz_attempts
        else 0.0,
        "roadmap_completion_rate": round((roadmap_done / roadmap_total) * 100.0, 1)
        if roadmap_total
        else 0.0,
        "project_submissions": int(project_subs),
        "verified_projects": int(verified_projects),
        "metric_definitions": {
            "evidenced_coverage": "Weighted average of min(effective_level/required_level, 1) * confidence",
            "average_confidence": "Arithmetic mean of highest evidence tier (0.3/0.6/0.8/1.0) across career skills",
        },
        "disclaimer": "Measures individual documented competency evidence only; does not rank students or predict employment.",
    }


@router.get("/institution/{institution_id}")
def get_institution_aggregate_analytics(
    institution_id: UUID,
    actor: User = Depends(require_roles(*INST_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    if actor.role != "super_admin" and actor.institution_id != institution_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-institution analytics access is forbidden.",
        )

    cohorts = db.scalars(select(Cohort).where(Cohort.institution_id == institution_id)).all()
    cohort_ids = [c.id for c in cohorts]
    member_user_ids = (
        list(
            set(
                db.scalars(
                    select(CohortMembership.user_id).where(
                        CohortMembership.cohort_id.in_(cohort_ids),
                        CohortMembership.member_role == "student",
                    )
                ).all()
            )
        )
        if cohort_ids
        else []
    )
    students = (
        db.scalars(select(User).where(User.id.in_(member_user_ids))).all()
        if member_user_ids
        else []
    )

    min_cohort_size = 3
    if len(students) < min_cohort_size:
        return {
            "institution_id": str(institution_id),
            "cohort_count": len(cohorts),
            "student_count": len(students),
            "min_cohort_size": min_cohort_size,
            "privacy_suppressed": True,
            "mean_claimed_coverage": None,
            "mean_evidenced_coverage": None,
            "total_evidence_items": None,
            "privacy_note": (
                f"Aggregate coverage suppressed for k>={min_cohort_size} cohort privacy protection; "
                "at least 3 enrolled students are required."
            ),
        }

    claimed_vals: list[float] = []
    evidenced_vals: list[float] = []
    for stu in students:
        if stu.profile and stu.profile.target_career_slug:
            _, res, _ = run_gap_analysis_for_user(db, stu)
            claimed_vals.append(res.claimed_coverage)
            evidenced_vals.append(res.evidenced_coverage)

    ev_count = (
        db.scalar(
            select(func.count(SkillEvidence.id)).where(SkillEvidence.user_id.in_(member_user_ids))
        )
        if member_user_ids
        else 0
    )

    # Anonymized aggregates only — never returns individual student rows or rankings
    return {
        "institution_id": str(institution_id),
        "cohort_count": len(cohorts),
        "student_count": len(students),
        "min_cohort_size": min_cohort_size,
        "privacy_suppressed": False,
        "mean_claimed_coverage": round(sum(claimed_vals) / len(claimed_vals), 1)
        if claimed_vals
        else 0.0,
        "mean_evidenced_coverage": round(sum(evidenced_vals) / len(evidenced_vals), 1)
        if evidenced_vals
        else 0.0,
        "total_evidence_items": int(ev_count or 0),
        "privacy_note": "Anonymized institutional aggregate only; individual student records require explicit mentorship consent.",
    }


@router.get("/quality")
def get_catalog_quality_intelligence(
    _actor: User = Depends(require_roles(*INST_ANALYTICS_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    domains = db.scalars(select(EducationDomain)).all()
    careers = db.scalars(select(CareerPath)).all()
    skills = db.scalars(select(Skill)).all()

    careers_by_domain: dict[str, int] = {d.name: 0 for d in domains}
    dom_names = {d.id: d.name for d in domains}
    stale_careers: list[dict] = []

    for c in careers:
        if c.domain_id in dom_names:
            careers_by_domain[dom_names[c.domain_id]] += 1
        if c.verification_status != "verified" or (c.next_review_at and c.next_review_at < now):
            stale_careers.append(
                {
                    "slug": c.slug,
                    "title": c.title,
                    "verification_status": c.verification_status,
                }
            )

    unverified_skills = [
        {"slug": s.slug, "name": s.name, "status": s.verification_status}
        for s in skills
        if s.verification_status != "verified"
    ]

    return {
        "total_domains": len(domains),
        "total_careers": len(careers),
        "total_competencies": len(skills),
        "careers_by_domain": careers_by_domain,
        "stale_or_unverified_careers": stale_careers,
        "unverified_competencies": unverified_skills,
    }
