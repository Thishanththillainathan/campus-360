"""API routes for Module 11: Opportunity Intelligence (Eligibility Checker, Skill Mapping, Conversion Analytics)."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.engine.competency import QUIZ_PASS_THRESHOLD, compute_effective_level
from app.models.advanced_learning import StudentCareerGoal
from app.models.assessment import QuizAttempt, SkillEvidence, StudentSkill
from app.models.campus_and_learning import OpportunitySkillMapping
from app.models.career import Skill
from app.models.credentials import CareerReadinessSnapshot
from app.models.opportunities import Opportunity, OpportunityApplication, OpportunityBookmark
from app.models.passport import SkillPassport
from app.models.roadmap import StudentTask
from app.models.user import User
from app.services.achievement_service import record_learning_activity

router = APIRouter(prefix="/opportunity-intelligence", tags=["opportunity-intelligence"])

ADMIN_ROLES = ("admin", "super_admin", "institution_admin", "campus_admin")


class OpportunitySkillMapRequest(BaseModel):
    skill_slug: str
    required_level: int = Field(default=2, ge=1, le=4)
    is_mandatory: bool = True


def _student_effective_skills(db: Session, user_id: UUID) -> dict[UUID, tuple[int, str]]:
    """Compute effective verified competency level for each skill of a user."""
    skills = db.scalars(select(Skill)).all()
    claims = {
        row.skill_id: row.claimed_level
        for row in db.scalars(select(StudentSkill).where(StudentSkill.user_id == user_id)).all()
    }
    ev_rows = db.scalars(
        select(SkillEvidence).where(SkillEvidence.user_id == user_id)
    ).all()
    completed_ids = {row.skill_id for row in ev_rows if row.evidence_type == "task_completed"}
    project_ids = {row.skill_id for row in ev_rows if row.evidence_type == "project_url"}
    best_quiz: dict[UUID, float] = {}
    for qa in db.scalars(select(QuizAttempt).where(QuizAttempt.user_id == user_id)).all():
        best_quiz[qa.skill_id] = max(best_quiz.get(qa.skill_id, 0.0), float(qa.score_percent))

    result: dict[UUID, tuple[int, str]] = {}
    for s in skills:
        eff, _ = compute_effective_level(
            claimed_level=claims.get(s.id, 0),
            has_completed_task=(s.id in completed_ids),
            has_project_url=(s.id in project_ids),
            best_quiz_score=best_quiz.get(s.id),
        )
        result[s.id] = (eff, s.name)
    return result


def evaluate_opportunity_for_user(
    *,
    opp: Opportunity,
    mappings: list[tuple[OpportunitySkillMapping, Skill]],
    passport: SkillPassport | None,
    student_skills: dict[UUID, tuple[int, str]],
    readiness_score: float | None,
    user_career_slugs: set[str],
) -> dict:
    checks: list[dict] = []
    has_failure = False
    has_missing_info = False

    # 1. Academic Year Check
    if opp.min_academic_year is not None or opp.max_academic_year is not None:
        yr = passport.academic_year if passport else None
        lo = opp.min_academic_year or 1
        hi = opp.max_academic_year or 6
        if yr is None:
            has_missing_info = True
            checks.append(
                {
                    "criterion": "Academic Year",
                    "status": "missing_info",
                    "explanation": f"Requires academic year {lo}-{hi}; set your academic year in Skill Passport.",
                }
            )
        elif lo <= yr <= hi:
            checks.append(
                {
                    "criterion": "Academic Year",
                    "status": "met",
                    "explanation": f"Year {yr} meets requirement ({lo}-{hi}).",
                }
            )
        else:
            has_failure = True
            checks.append(
                {
                    "criterion": "Academic Year",
                    "status": "failed",
                    "explanation": f"Year {yr} falls outside eligible range ({lo}-{hi}).",
                }
            )

    # 2. Eligible Departments
    allowed_depts = [d.strip().lower() for d in (opp.eligible_departments_json or []) if d]
    if allowed_depts:
        dept = passport.department.strip().lower() if (passport and passport.department) else None
        if not dept:
            has_missing_info = True
            checks.append(
                {
                    "criterion": "Department",
                    "status": "missing_info",
                    "explanation": f"Restricted to {', '.join(opp.eligible_departments_json)}; update department in Skill Passport.",
                }
            )
        elif any(d in dept or dept in d for d in allowed_depts):
            checks.append(
                {
                    "criterion": "Department",
                    "status": "met",
                    "explanation": f"Department '{passport.department}' matches eligibility list.",
                }
            )
        else:
            has_failure = True
            checks.append(
                {
                    "criterion": "Department",
                    "status": "failed",
                    "explanation": f"Department '{passport.department}' is not in {', '.join(opp.eligible_departments_json)}.",
                }
            )

    # 3. Minimum Readiness Score
    if opp.min_readiness_score is not None:
        if readiness_score is None:
            has_missing_info = True
            checks.append(
                {
                    "criterion": "Career Readiness Score",
                    "status": "missing_info",
                    "explanation": f"Requires >= {opp.min_readiness_score:.0f}% readiness score; evaluate your Career Intelligence score.",
                }
            )
        elif readiness_score >= opp.min_readiness_score:
            checks.append(
                {
                    "criterion": "Career Readiness Score",
                    "status": "met",
                    "explanation": f"Your readiness score ({readiness_score:.1f}%) meets >= {opp.min_readiness_score:.0f}%.",
                }
            )
        else:
            has_failure = True
            checks.append(
                {
                    "criterion": "Career Readiness Score",
                    "status": "failed",
                    "explanation": f"Your readiness score ({readiness_score:.1f}%) is below {opp.min_readiness_score:.0f}%.",
                }
            )

    # 4. Mapped Skills Check
    mapped_skill_items = []
    for mapping, skill in mappings:
        eff_lvl, _ = student_skills.get(skill.id, (0, skill.name))
        met = eff_lvl >= mapping.required_level
        if not met and mapping.is_mandatory:
            has_failure = True
        mapped_skill_items.append(
            {
                "skill_slug": skill.slug,
                "skill_name": skill.name,
                "required_level": mapping.required_level,
                "current_level": eff_lvl,
                "is_mandatory": mapping.is_mandatory,
                "met": met,
            }
        )
        checks.append(
            {
                "criterion": f"Skill: {skill.name}",
                "status": "met" if met else ("failed" if mapping.is_mandatory else "missing_info"),
                "explanation": (
                    f"Verified level {eff_lvl} meets target {mapping.required_level}."
                    if met
                    else f"Verified level {eff_lvl}/{mapping.required_level} ({'Mandatory' if mapping.is_mandatory else 'Preferred'})."
                ),
            }
        )

    if not checks:
        eligibility_status = "eligible"
        checks.append(
            {
                "criterion": "Open Eligibility",
                "status": "met",
                "explanation": opp.eligibility or "Open to all active CAMPUS 360 students.",
            }
        )
    elif has_failure:
        eligibility_status = "ineligible"
    elif has_missing_info:
        eligibility_status = "missing_info"
    else:
        eligibility_status = "eligible"

    rec_careers = set(opp.recommended_career_slugs_json or [])
    career_overlap = sorted(rec_careers & user_career_slugs)
    if career_overlap:
        career_relevance = "High Career Match"
    elif rec_careers:
        career_relevance = "Adjacent Track"
    else:
        career_relevance = "General Opportunity"

    days_remaining = (opp.deadline - date.today()).days if opp.deadline else None
    checklist = []
    for sk in mapped_skill_items:
        if not sk["met"]:
            checklist.append(f"Reach level {sk['required_level']} in {sk['skill_name']}")
    if opp.min_academic_year and (passport is None or passport.academic_year is None):
        checklist.append("Complete Academic Year in Skill Passport")
    if opp.deadline:
        checklist.append(f"Submit application before {opp.deadline.isoformat()}")

    return {
        "opportunity_id": str(opp.id),
        "title": opp.title,
        "type": opp.type,
        "organizer": opp.organizer,
        "deadline": opp.deadline.isoformat() if opp.deadline else None,
        "days_remaining": days_remaining,
        "eligibility_status": eligibility_status,
        "career_relevance": career_relevance,
        "matched_careers": career_overlap,
        "criteria_checks": checks,
        "mapped_skills": mapped_skill_items,
        "readiness_checklist": checklist,
    }


@router.get("/feed")
def get_opportunity_intelligence_feed(
    q: str | None = Query(default=None),
    eligibility: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    opps = db.scalars(
        select(Opportunity).where(Opportunity.status == "active").order_by(Opportunity.deadline.asc().nulls_last())
    ).all()
    all_mappings = db.execute(
        select(OpportunitySkillMapping, Skill).join(Skill, Skill.id == OpportunitySkillMapping.skill_id)
    ).all()
    maps_by_opp: dict[UUID, list[tuple[OpportunitySkillMapping, Skill]]] = {}
    for m, s in all_mappings:
        maps_by_opp.setdefault(m.opportunity_id, []).append((m, s))

    passport = db.scalar(select(SkillPassport).where(SkillPassport.user_id == current_user.id))
    student_skills = _student_effective_skills(db, current_user.id)
    latest_snap = db.scalar(
        select(CareerReadinessSnapshot.total_score)
        .where(CareerReadinessSnapshot.user_id == current_user.id)
        .order_by(CareerReadinessSnapshot.created_at.desc())
        .limit(1)
    )
    from app.models.career import CareerPath

    goal_slugs = set(
        db.scalars(
            select(CareerPath.slug)
            .join(StudentCareerGoal, StudentCareerGoal.career_id == CareerPath.id)
            .where(StudentCareerGoal.user_id == current_user.id)
        ).all()
    )
    if current_user.profile and current_user.profile.target_career_slug:
        goal_slugs.add(current_user.profile.target_career_slug)

    q_lower = q.strip().lower() if q else None
    results = []
    for opp in opps:
        if q_lower and q_lower not in opp.title.lower() and q_lower not in opp.organizer.lower():
            continue
        ev = evaluate_opportunity_for_user(
            opp=opp,
            mappings=maps_by_opp.get(opp.id, []),
            passport=passport,
            student_skills=student_skills,
            readiness_score=float(latest_snap) if latest_snap is not None else None,
            user_career_slugs=goal_slugs,
        )
        if eligibility and ev["eligibility_status"] != eligibility:
            continue
        results.append(ev)

    rank_order = {"eligible": 0, "missing_info": 1, "ineligible": 2}
    results.sort(key=lambda r: (0 if r["career_relevance"] == "High Career Match" else 1, rank_order.get(r["eligibility_status"], 9)))
    return results


@router.get("/analytics/me")
def get_my_opportunity_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    bookmarks = db.scalars(
        select(OpportunityBookmark).where(OpportunityBookmark.user_id == current_user.id)
    ).all()
    apps = db.scalars(
        select(OpportunityApplication).where(OpportunityApplication.user_id == current_user.id)
    ).all()

    by_status: dict[str, int] = {}
    for a in apps:
        by_status[a.status] = by_status.get(a.status, 0) + 1

    submitted_total = sum(cnt for st, cnt in by_status.items() if st != "SAVED")
    positive_outcomes = by_status.get("SHORTLISTED", 0) + by_status.get("SELECTED", 0)
    conversion_rate = round((positive_outcomes / submitted_total) * 100.0, 1) if submitted_total > 0 else 0.0

    # Upcoming deadlines within 14 days for bookmarked or saved items
    saved_opp_ids = {b.opportunity_id for b in bookmarks} | {a.opportunity_id for a in apps if a.status == "SAVED"}
    upcoming_deadlines = []
    if saved_opp_ids:
        today = date.today()
        opps = db.scalars(
            select(Opportunity).where(
                Opportunity.id.in_(list(saved_opp_ids)),
                Opportunity.status == "active",
                Opportunity.deadline.is_not(None),
                Opportunity.deadline >= today,
            ).order_by(Opportunity.deadline.asc())
        ).all()
        for o in opps:
            days_left = (o.deadline - today).days
            if days_left <= 14:
                upcoming_deadlines.append(
                    {
                        "opportunity_id": str(o.id),
                        "title": o.title,
                        "deadline": o.deadline.isoformat(),
                        "days_remaining": days_left,
                    }
                )

    return {
        "bookmarked_count": len(bookmarks),
        "applications_total": len(apps),
        "status_breakdown": by_status,
        "conversion_rate_percent": conversion_rate,
        "upcoming_deadlines": upcoming_deadlines,
    }


@router.get("/{opportunity_id}/eligibility")
def check_single_opportunity_eligibility(
    opportunity_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    mappings = db.execute(
        select(OpportunitySkillMapping, Skill)
        .join(Skill, Skill.id == OpportunitySkillMapping.skill_id)
        .where(OpportunitySkillMapping.opportunity_id == opp.id)
    ).all()
    passport = db.scalar(select(SkillPassport).where(SkillPassport.user_id == current_user.id))
    student_skills = _student_effective_skills(db, current_user.id)
    latest_snap = db.scalar(
        select(CareerReadinessSnapshot.total_score)
        .where(CareerReadinessSnapshot.user_id == current_user.id)
        .order_by(CareerReadinessSnapshot.created_at.desc())
        .limit(1)
    )
    from app.models.career import CareerPath

    goal_slugs = set(
        db.scalars(
            select(CareerPath.slug)
            .join(StudentCareerGoal, StudentCareerGoal.career_id == CareerPath.id)
            .where(StudentCareerGoal.user_id == current_user.id)
        ).all()
    )
    if current_user.profile and current_user.profile.target_career_slug:
        goal_slugs.add(current_user.profile.target_career_slug)

    return evaluate_opportunity_for_user(
        opp=opp,
        mappings=mappings,
        passport=passport,
        student_skills=student_skills,
        readiness_score=float(latest_snap) if latest_snap is not None else None,
        user_career_slugs=goal_slugs,
    )


@router.post("/{opportunity_id}/skills", status_code=status.HTTP_201_CREATED)
def map_skill_to_opportunity(
    opportunity_id: UUID,
    payload: OpportunitySkillMapRequest,
    _actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    skill = db.scalar(select(Skill).where(Skill.slug == payload.skill_slug))
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found.")

    existing = db.scalar(
        select(OpportunitySkillMapping).where(
            OpportunitySkillMapping.opportunity_id == opp.id,
            OpportunitySkillMapping.skill_id == skill.id,
        )
    )
    if existing is None:
        existing = OpportunitySkillMapping(
            opportunity_id=opp.id,
            skill_id=skill.id,
            required_level=payload.required_level,
            is_mandatory=payload.is_mandatory,
        )
        db.add(existing)
    else:
        existing.required_level = payload.required_level
        existing.is_mandatory = payload.is_mandatory
    db.commit()
    return {"opportunity_id": str(opp.id), "skill_slug": skill.slug, "required_level": existing.required_level}


@router.post("/{opportunity_id}/prep-tasks", status_code=status.HTTP_201_CREATED)
def create_opportunity_prep_tasks_in_planner(
    opportunity_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    eval_data = check_single_opportunity_eligibility(opportunity_id, current_user, db)
    checklist = eval_data["readiness_checklist"] or [f"Prepare application materials for {opp.title}"]

    existing_titles = set(
        db.scalars(select(StudentTask.title).where(StudentTask.user_id == current_user.id)).all()
    )
    created = 0
    due = opp.deadline - timedelta(days=2) if opp.deadline else (date.today() + timedelta(days=5))
    for item in checklist:
        task_title = f"[{opp.title[:45]}] {item}"[:200]
        if task_title in existing_titles:
            continue
        db.add(
            StudentTask(
                user_id=current_user.id,
                title=task_title,
                notes=f"Auto-created from Opportunity Intelligence readiness checklist for {opp.title}.",
                due_date=due,
                priority="high",
                status="todo",
                task_kind="deadline",
                subject=opp.type,
            )
        )
        created += 1

    db.commit()
    if created > 0:
        record_learning_activity(
            db,
            user_id=current_user.id,
            points=10,
            reason=f"Created prep checklist for {opp.title}",
            reference_type="opportunity_prep",
            reference_id=str(opp.id),
            idempotency_key=f"opp_prep:{opp.id}:{current_user.id}",
        )
    return {"created_tasks": created, "checklist": checklist}
