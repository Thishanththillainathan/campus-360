"""Service layer for Module 9: Career Intelligence & Readiness."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.engine.competency import QUIZ_PASS_THRESHOLD
from app.engine.readiness import ReadinessWeights, compute_career_readiness_score
from app.models.advanced_learning import AssessmentSubmission
from app.models.assessment import QuizAttempt, StudentSkill
from app.models.campus_and_learning import LearningMilestone, LearningResource
from app.models.career import CareerPath, CareerRequirement, Skill
from app.models.credentials import (
    CareerReadinessConfig,
    CareerReadinessSnapshot,
    CredentialRecord,
)
from app.models.lab_and_placement import PlacementAttempt, PreparationTask
from app.models.passport import Certificate
from app.models.roadmap import LearningTask, RoadmapStage, RoadmapTask, StudentTask
from app.models.student_projects import ProjectEvidence, ProjectSkill, StudentProject
from app.models.user import User
from app.services.analysis_service import run_gap_analysis_for_user


def get_or_create_readiness_config(db: Session) -> CareerReadinessConfig:
    cfg = db.scalar(
        select(CareerReadinessConfig).where(CareerReadinessConfig.config_key == "default")
    )
    if cfg is None:
        cfg = CareerReadinessConfig(config_key="default")
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def calculate_career_intelligence(
    db: Session,
    user: User,
    career_slug: str | None = None,
    *,
    save_snapshot: bool = False,
    trigger_source: str = "dashboard_view",
) -> dict:
    """Compute unified Career Readiness Score and Career Gap Analysis with planner/resource links."""
    career, gap_result, _ = run_gap_analysis_for_user(db, user, career_slug)
    cfg = get_or_create_readiness_config(db)
    weights = ReadinessWeights(
        verified_skills=cfg.weight_verified_skills,
        assessments=cfg.weight_assessments,
        projects=cfg.weight_projects,
        certificates=cfg.weight_certificates,
        placement=cfg.weight_placement,
        roadmap=cfg.weight_roadmap,
    )

    skill_ids_by_slug = {s.slug: s.id for s in db.scalars(select(Skill)).all()}
    req_skill_ids = [skill_ids_by_slug[s.skill_slug] for s in gap_result.skills if s.skill_slug in skill_ids_by_slug]

    # 1. Assessments passed + average best score across required career skills
    quiz_scores = [
        s.best_quiz_score for s in gap_result.skills if s.best_quiz_score is not None
    ]
    passed_quiz_slugs = {
        s.skill_slug
        for s in gap_result.skills
        if s.best_quiz_score is not None and s.best_quiz_score >= QUIZ_PASS_THRESHOLD
    }
    # Also include passed discipline assessment submissions
    passed_sub_skill_ids = set(
        db.scalars(
            select(AssessmentSubmission.skill_id).where(
                AssessmentSubmission.user_id == user.id,
                AssessmentSubmission.passed.is_(True),
            )
        ).all()
    )
    for slug, sid in skill_ids_by_slug.items():
        if sid in passed_sub_skill_ids:
            passed_quiz_slugs.add(slug)

    avg_quiz = sum(quiz_scores) / len(quiz_scores) if quiz_scores else 0.0

    # 2. Approved vs pending project evidence mapped to required skills
    approved_ev_skill_ids = set(
        db.scalars(
            select(ProjectSkill.skill_id)
            .join(StudentProject, StudentProject.id == ProjectSkill.project_id)
            .join(ProjectEvidence, ProjectEvidence.project_id == StudentProject.id)
            .where(
                StudentProject.user_id == user.id,
                ProjectEvidence.status == "approved",
            )
        ).all()
    )
    pending_project_count = int(
        db.scalar(
            select(func.count(ProjectEvidence.id))
            .join(StudentProject, StudentProject.id == ProjectEvidence.project_id)
            .where(
                StudentProject.user_id == user.id,
                ProjectEvidence.status == "pending",
            )
        )
        or 0
    )
    approved_career_skills_count = sum(1 for sid in req_skill_ids if sid in approved_ev_skill_ids)

    # 3. Verified vs pending certificates (excluding revoked/expired credentials)
    now = datetime.now(timezone.utc)
    revoked_cert_refs = set(
        db.scalars(
            select(CredentialRecord.reference_id).where(
                CredentialRecord.user_id == user.id,
                CredentialRecord.credential_type == "certificate",
                CredentialRecord.status == "revoked",
            )
        ).all()
    )
    certs = db.scalars(select(Certificate).where(Certificate.user_id == user.id)).all()
    verified_certs_count = 0
    pending_certs_count = 0
    for c in certs:
        if c.id in revoked_cert_refs:
            continue
        if c.expires_at and c.expires_at < now.date():
            continue
        if c.verification_status == "verified":
            verified_certs_count += 1
        elif c.verification_status == "pending":
            pending_certs_count += 1

    # 4. Placement readiness
    best_placement = float(
        db.scalar(
            select(func.max(PlacementAttempt.score)).where(
                PlacementAttempt.user_id == user.id,
                PlacementAttempt.score.is_not(None),
            )
        )
        or 0.0
    )
    prep_tasks = db.scalars(
        select(PreparationTask).where(PreparationTask.user_id == user.id)
    ).all()
    total_prep_tasks = len(prep_tasks)
    completed_prep_tasks = sum(1 for t in prep_tasks if t.status == "completed")

    # 5. Roadmap + learning milestones
    roadmap_tasks = db.scalars(
        select(RoadmapTask)
        .join(RoadmapStage, RoadmapStage.id == RoadmapTask.stage_id)
        .where(
            RoadmapStage.user_id == user.id,
            RoadmapStage.career_id == career.id,
        )
    ).all()
    milestones = db.scalars(
        select(LearningMilestone).where(
            LearningMilestone.user_id == user.id,
            (LearningMilestone.career_slug == career.slug) | (LearningMilestone.career_slug.is_(None)),
        )
    ).all()
    total_roadmap_items = len(roadmap_tasks) + len(milestones)
    completed_roadmap_items = sum(1 for t in roadmap_tasks if t.is_completed) + sum(
        1 for m in milestones if m.status == "completed"
    )

    readiness = compute_career_readiness_score(
        evidenced_coverage=gap_result.evidenced_coverage,
        required_skill_count=len(gap_result.skills),
        passed_assessments_count=len(passed_quiz_slugs),
        avg_best_quiz_score=avg_quiz,
        approved_project_skills_count=approved_career_skills_count,
        pending_project_count=pending_project_count,
        verified_certificates_count=verified_certs_count,
        pending_certificates_count=pending_certs_count,
        best_placement_score=best_placement,
        completed_prep_tasks=completed_prep_tasks,
        total_prep_tasks=total_prep_tasks,
        completed_roadmap_items=completed_roadmap_items,
        total_roadmap_items=total_roadmap_items,
        weights=weights,
    )

    if save_snapshot:
        snap = CareerReadinessSnapshot(
            user_id=user.id,
            career_id=career.id,
            total_score=readiness.total_score,
            verified_skills_score=readiness.verified_skills_score,
            assessments_score=readiness.assessments_score,
            projects_score=readiness.projects_score,
            certificates_score=readiness.certificates_score,
            placement_score=readiness.placement_score,
            roadmap_score=readiness.roadmap_score,
            breakdown_json={
                "tier": readiness.tier,
                "formula": readiness.formula_summary,
                "claimed_coverage": gap_result.claimed_coverage,
                "evidenced_coverage": gap_result.evidenced_coverage,
            },
            trigger_source=trigger_source,
        )
        db.add(snap)
        db.commit()

    # Load curated learning resources and planner tasks for prioritized gap recommendations
    resources = db.scalars(
        select(LearningResource).where(LearningResource.is_active.is_(True))
    ).all()
    resources_by_skill: dict = {}
    for r in resources:
        if r.skill_id:
            resources_by_skill.setdefault(r.skill_id, []).append(
                {
                    "id": str(r.id),
                    "title": r.title,
                    "resource_type": r.resource_type,
                    "url": r.url,
                    "provider": r.provider,
                    "estimated_minutes": r.estimated_minutes,
                }
            )

    existing_planner_titles = set(
        db.scalars(select(StudentTask.title).where(StudentTask.user_id == user.id)).all()
    )

    gap_items = []
    for sk in gap_result.skills:
        sid = skill_ids_by_slug.get(sk.skill_slug)
        expected_task_title = f"Build & verify {sk.skill_name} for {career.title}"
        gap_items.append(
            {
                "skill_slug": sk.skill_slug,
                "skill_name": sk.skill_name,
                "category": sk.category,
                "required_level": sk.required_level,
                "claimed_level": sk.claimed_level,
                "effective_level": sk.effective_level,
                "gap": sk.gap,
                "status": sk.status,
                "is_locked": sk.is_locked,
                "lock_reason": sk.lock_reason,
                "priority_score": sk.priority_score,
                "confidence": sk.confidence,
                "explanation": sk.explanation,
                "recommended_resources": resources_by_skill.get(sid, [])[:3] if sid else [],
                "in_planner": expected_task_title in existing_planner_titles,
            }
        )

    history_rows = db.scalars(
        select(CareerReadinessSnapshot)
        .where(
            CareerReadinessSnapshot.user_id == user.id,
            CareerReadinessSnapshot.career_id == career.id,
        )
        .order_by(CareerReadinessSnapshot.created_at.desc())
        .limit(20)
    ).all()

    recommended_activities = []
    for g in [item for item in gap_items if item["status"] != "met"][:4]:
        recommended_activities.append(
            {
                "skill_slug": g["skill_slug"],
                "skill_name": g["skill_name"],
                "action": (
                    f"Pass the {g['skill_name']} verification quiz and attach project evidence."
                    if g["status"] == "missing"
                    else f"Advance {g['skill_name']} from level {g['effective_level']} to {g['required_level']}."
                ),
                "priority_score": g["priority_score"],
                "in_planner": g["in_planner"],
            }
        )

    return {
        "career_slug": career.slug,
        "career_title": career.title,
        "readiness_score": readiness.total_score,
        "readiness_tier": readiness.tier,
        "formula_summary": readiness.formula_summary,
        "claimed_coverage": gap_result.claimed_coverage,
        "evidenced_coverage": gap_result.evidenced_coverage,
        "verification_gap": gap_result.coverage_gap,
        "met_count": gap_result.met_count,
        "weak_count": gap_result.partial_count,
        "missing_count": gap_result.missing_count,
        "locked_count": gap_result.locked_count,
        "components": [asdict(c) for c in readiness.components],
        "skills": gap_items,
        "recommended_activities": recommended_activities,
        "history": [
            {
                "id": str(h.id),
                "total_score": h.total_score,
                "verified_skills_score": h.verified_skills_score,
                "assessments_score": h.assessments_score,
                "projects_score": h.projects_score,
                "certificates_score": h.certificates_score,
                "placement_score": h.placement_score,
                "roadmap_score": h.roadmap_score,
                "trigger_source": h.trigger_source,
                "created_at": h.created_at.isoformat(),
            }
            for h in reversed(history_rows)
        ],
        "disclaimer": (
            "Career Readiness Score reflects deterministic verified competencies, assessments, "
            "approved projects, certificates, placement prep, and roadmap completion — not a hiring guarantee."
        ),
    }


def recalculate_readiness_on_event(db: Session, user: User, trigger_source: str) -> float | None:
    """Safely recalculate & snapshot readiness score when related student records change."""
    try:
        res = calculate_career_intelligence(
            db, user, career_slug=None, save_snapshot=True, trigger_source=trigger_source
        )
        return float(res["readiness_score"])
    except Exception:
        return None
