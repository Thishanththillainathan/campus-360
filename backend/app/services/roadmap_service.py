"""Roadmap generation, task completion, and recalculation persistence service."""

from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.graph import validate_acyclic_and_depths
from app.engine.roadmap import STAGE_TITLES
from app.models.assessment import SkillEvidence
from app.models.career import CareerPath
from app.models.roadmap import LearningTask, RoadmapStage, RoadmapTask, StudentTask
from app.models.user import User
from app.schemas.quiz import RecalculationDiffResponse
from app.schemas.roadmap import (
    CompleteTaskResponse,
    RoadmapResponse,
    RoadmapStageResponse,
    RoadmapTaskResponse,
)
from app.services.achievement_service import record_learning_activity
from app.services.analysis_service import (
    record_recalculation_snapshot,
    run_gap_analysis_for_user,
)


def _sync_roadmap_rows(
    db: Session,
    user: User,
    career: CareerPath,
    analysis,
    edges,
) -> RoadmapResponse:
    skill_by_slug = {req.skill.slug: req.skill for req in career.requirements}
    all_slugs = set(skill_by_slug.keys())
    depths = validate_acyclic_and_depths(all_slugs, edges)
    eval_by_slug = {s.skill_slug: s for s in analysis.skills}

    # Preserve completion timestamps and planner links before rebuilding stage layout
    existing_tasks = db.scalars(
        select(RoadmapTask)
        .join(RoadmapStage, RoadmapStage.id == RoadmapTask.stage_id)
        .where(
            RoadmapStage.user_id == user.id,
            RoadmapStage.career_id == career.id,
        )
    ).all()
    completed_state: dict[UUID, tuple[UUID, bool, datetime | None]] = {
        t.learning_task_id: (t.id, t.is_completed, t.completed_at) for t in existing_tasks
    }
    completed_skill_ids = {t.skill_id for t in existing_tasks if t.is_completed}

    # Remember any planner tasks linked to existing roadmap tasks by learning_task_id
    existing_rt_by_lt = {t.learning_task_id: t.id for t in existing_tasks}
    planner_links: dict[UUID, list[StudentTask]] = defaultdict(list)
    if existing_rt_by_lt:
        linked_planner_tasks = db.scalars(
            select(StudentTask).where(
                StudentTask.user_id == user.id,
                StudentTask.roadmap_task_id.in_(list(existing_rt_by_lt.values())),
            )
        ).all()
        lt_by_rt = {rt_id: lt_id for lt_id, rt_id in existing_rt_by_lt.items()}
        for pt in linked_planner_tasks:
            if pt.roadmap_task_id in lt_by_rt:
                planner_links[lt_by_rt[pt.roadmap_task_id]].append(pt)
                pt.roadmap_task_id = None

    # Delete previous stage rows for this user + career cleanly and flush before re-inserting preserved task IDs
    old_stages = db.scalars(
        select(RoadmapStage).where(
            RoadmapStage.user_id == user.id,
            RoadmapStage.career_id == career.id,
        )
    ).all()
    for st in old_stages:
        db.delete(st)
    db.flush()
    for t in existing_tasks:
        if t in db:
            db.expunge(t)

    # Include skills with gap > 0 OR already completed tasks so progress stays visible
    included_evals = [
        s
        for s in analysis.skills
        if s.gap > 0 or skill_by_slug[s.skill_slug].id in completed_skill_ids
    ]

    by_depth: dict[int, list] = defaultdict(list)
    for ev in included_evals:
        by_depth[depths.get(ev.skill_slug, 0)].append(ev)

    learning_tasks_all = db.scalars(
        select(LearningTask)
        .where(LearningTask.skill_id.in_([s.id for s in skill_by_slug.values()]))
        .order_by(LearningTask.order_index)
    ).all()
    lt_by_skill: dict[UUID, list[LearningTask]] = defaultdict(list)
    for lt in learning_tasks_all:
        lt_by_skill[lt.skill_id].append(lt)

    stage_responses: list[RoadmapStageResponse] = []
    total_tasks = 0
    completed_tasks = 0

    for stage_idx, depth in enumerate(sorted(by_depth.keys()), start=1):
        ordered_skills = sorted(
            by_depth[depth],
            key=lambda s: (-s.priority_score, s.estimated_effort_hours, s.skill_name),
        )
        stage_title = STAGE_TITLES.get(
            depth, f"Stage {stage_idx} · Specialization (Depth {depth})"
        )
        stage = RoadmapStage(
            user_id=user.id,
            career_id=career.id,
            stage_number=stage_idx,
            title=stage_title,
            depth=depth,
        )
        db.add(stage)
        db.flush()

        task_responses: list[RoadmapTaskResponse] = []
        for skill_eval in ordered_skills:
            skill = skill_by_slug[skill_eval.skill_slug]
            for lt in lt_by_skill[skill.id]:
                prev = completed_state.get(lt.id)
                if prev is not None:
                    prev_id, is_comp, comp_at = prev
                    rt = RoadmapTask(
                        id=prev_id,
                        stage_id=stage.id,
                        user_id=user.id,
                        skill_id=skill.id,
                        learning_task_id=lt.id,
                        is_completed=is_comp,
                        completed_at=comp_at,
                        priority_score=skill_eval.priority_score,
                    )
                else:
                    is_comp = False
                    rt = RoadmapTask(
                        stage_id=stage.id,
                        user_id=user.id,
                        skill_id=skill.id,
                        learning_task_id=lt.id,
                        is_completed=False,
                        completed_at=None,
                        priority_score=skill_eval.priority_score,
                    )
                db.add(rt)
                db.flush()

                # Re-attach any planner task that was linked to this learning task
                for pt in planner_links.get(lt.id, []):
                    pt.roadmap_task_id = rt.id

                total_tasks += 1
                if is_comp:
                    completed_tasks += 1

                ev_live = eval_by_slug[skill.slug]
                task_responses.append(
                    RoadmapTaskResponse(
                        id=rt.id,
                        learning_task_id=lt.id,
                        skill_slug=skill.slug,
                        skill_name=skill.name,
                        title=lt.title,
                        task_type=lt.task_type,
                        description=lt.description,
                        resource_url=lt.resource_url,
                        estimated_hours=lt.estimated_hours,
                        priority_score=rt.priority_score,
                        is_completed=rt.is_completed,
                        completed_at=rt.completed_at,
                        is_locked=ev_live.is_locked,
                        lock_reason=ev_live.lock_reason,
                    )
                )

        stage_responses.append(
            RoadmapStageResponse(
                id=stage.id,
                stage_number=stage.stage_number,
                title=stage.title,
                depth=stage.depth,
                tasks=task_responses,
            )
        )

    db.commit()
    return RoadmapResponse(
        career_slug=career.slug,
        career_title=career.title,
        claimed_coverage=analysis.claimed_coverage,
        evidenced_coverage=analysis.evidenced_coverage,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        stages=stage_responses,
    )


def generate_roadmap(
    db: Session,
    user: User,
    career_slug: str | None = None,
    record_history: bool = True,
) -> RoadmapResponse:
    """Generate or recalculate the student's prerequisite-ordered roadmap."""
    career, analysis, edges = run_gap_analysis_for_user(db, user, career_slug)
    roadmap = _sync_roadmap_rows(db, user, career, analysis, edges)
    if record_history:
        record_recalculation_snapshot(
            db,
            user,
            before=None,
            event_type="roadmap_generated",
            event_summary=f"Generated {len(roadmap.stages)}-stage roadmap for {career.title}",
            career_slug=career.slug,
        )
    return roadmap


def get_current_roadmap(
    db: Session,
    user: User,
    career_slug: str | None = None,
) -> RoadmapResponse:
    """Retrieve the current roadmap, generating one if none exists yet."""
    career, analysis, edges = run_gap_analysis_for_user(db, user, career_slug)
    existing_stage = db.scalar(
        select(RoadmapStage).where(
            RoadmapStage.user_id == user.id,
            RoadmapStage.career_id == career.id,
        )
    )
    if existing_stage is None:
        return _sync_roadmap_rows(db, user, career, analysis, edges)

    # Refresh lock states and priority ordering from live analysis
    return _sync_roadmap_rows(db, user, career, analysis, edges)


def complete_roadmap_task(
    db: Session,
    user: User,
    roadmap_task_id: UUID,
) -> CompleteTaskResponse:
    """Complete a student's unlocked roadmap task, record evidence, and return diff."""
    rt = db.scalar(
        select(RoadmapTask).where(
            RoadmapTask.id == roadmap_task_id,
            RoadmapTask.user_id == user.id,
        )
    )
    if rt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap task not found.",
        )

    career, before_analysis, _ = run_gap_analysis_for_user(db, user)
    eval_by_slug = {s.skill_slug: s for s in before_analysis.skills}

    lt = db.scalar(select(LearningTask).where(LearningTask.id == rt.learning_task_id))
    from app.models.career import Skill

    skill = db.scalar(select(Skill).where(Skill.id == rt.skill_id))
    if lt is None or skill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated learning task not found.",
        )

    skill_eval = eval_by_slug.get(skill.slug)
    if skill_eval and skill_eval.is_locked:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot complete locked skill '{skill.name}'. {skill_eval.lock_reason}",
        )

    if not rt.is_completed:
        rt.is_completed = True
        rt.completed_at = datetime.now(timezone.utc)

        evidence_title = f"Completed: {lt.title}"
        existing_ev = db.scalar(
            select(SkillEvidence).where(
                SkillEvidence.user_id == user.id,
                SkillEvidence.skill_id == skill.id,
                SkillEvidence.evidence_type == "task_completed",
                SkillEvidence.title == evidence_title,
            )
        )
        if existing_ev is None:
            db.add(
                SkillEvidence(
                    user_id=user.id,
                    skill_id=skill.id,
                    evidence_type="task_completed",
                    title=evidence_title,
                    url=lt.resource_url,
                    is_demo=False,
                )
            )
        db.commit()
        record_learning_activity(
            db,
            user_id=user.id,
            points=30,
            reason=f"Completed roadmap milestone: {lt.title}",
            reference_type="roadmap_task",
            reference_id=str(rt.id),
            idempotency_key=f"roadmap_task:{rt.id}",
        )

    rt_completed_at = rt.completed_at
    rt_priority_score = rt.priority_score

    after_analysis, diff = record_recalculation_snapshot(
        db,
        user,
        before=before_analysis,
        event_type="roadmap_task_completed",
        event_summary=f"Completed '{lt.title}' for {skill.name}",
        career_slug=career.slug,
    )

    updated_roadmap = get_current_roadmap(db, user, career.slug)
    updated_task = next(
        (
            t
            for st in updated_roadmap.stages
            for t in st.tasks
            if t.learning_task_id == lt.id
        ),
        None,
    )
    if updated_task is None:
        updated_task = RoadmapTaskResponse(
            id=roadmap_task_id,
            learning_task_id=lt.id,
            skill_slug=skill.slug,
            skill_name=skill.name,
            title=lt.title,
            task_type=lt.task_type,
            description=lt.description,
            resource_url=lt.resource_url,
            estimated_hours=lt.estimated_hours,
            priority_score=rt_priority_score,
            is_completed=True,
            completed_at=rt_completed_at,
            is_locked=False,
            lock_reason=None,
        )

    if diff is None:
        diff_resp = RecalculationDiffResponse(
            claimed_before=before_analysis.claimed_coverage,
            claimed_after=after_analysis.claimed_coverage,
            evidenced_before=before_analysis.evidenced_coverage,
            evidenced_after=after_analysis.evidenced_coverage,
            evidenced_delta=0.0,
            newly_unlocked_skills=[],
            reordered_top_priorities=[],
            summary="No coverage change.",
        )
    else:
        diff_resp = RecalculationDiffResponse(**diff.__dict__)

    return CompleteTaskResponse(
        task=updated_task,
        roadmap=updated_roadmap,
        diff=diff_resp,
    )
