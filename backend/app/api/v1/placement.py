import re
from collections import defaultdict
from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.assessment import QuizAttempt
from app.models.campus_and_learning import InterviewExperience, MockInterviewSession
from app.models.career import Skill
from app.models.credentials import CareerReadinessSnapshot
from app.models.lab_and_placement import (
    CodingPracticeLog,
    CompanyProfile,
    InterviewPrompt,
    InterviewRecord,
    JobApplication,
    LabProject,
    PlacementAttempt,
    PlacementQuestion,
    PlacementQuestionSet,
    PlacementResponse,
    PreparationTask,
    ProjectSubmission,
    ResumeProfile,
)
from app.models.passport import Certificate, SkillPassport
from app.models.student_projects import StudentProject
from app.models.user import User
from app.schemas.lab_placement import (
    CodingPracticeCreateRequest,
    CodingPracticeResponse,
    CompanyProfileResponse,
    InterviewPromptResponse,
    InterviewRecordCreateRequest,
    InterviewRecordResponse,
    InterviewRecordUpdateRequest,
    JdMatchRequest,
    JdMatchResponse,
    JobApplicationCreateRequest,
    JobApplicationResponse,
    JobApplicationUpdateRequest,
    PlacementAnalyticsResponse,
    PlacementAttemptResponse,
    PlacementAttemptStartRequest,
    PlacementAttemptSubmitRequest,
    PlacementQuestionFeedback,
    PlacementQuestionPublic,
    PlacementQuestionSetDetail,
    PlacementQuestionSetSummary,
    PreparationTaskCreateRequest,
    PreparationTaskResponse,
    PreparationTaskUpdateRequest,
    ResumeProfileResponse,
    ResumeProfileUpdateRequest,
)
from app.services.achievement_service import record_learning_activity
from app.services.career_intelligence_service import recalculate_readiness_on_event
from app.services.analysis_service import run_gap_analysis_for_user

router = APIRouter(prefix="/placement", tags=["placement"])


def _get_or_create_resume(db: Session, user: User) -> ResumeProfile:
    resume = db.scalar(select(ResumeProfile).where(ResumeProfile.user_id == user.id))
    if resume is not None:
        return resume
    education = []
    if user.profile and user.profile.college:
        education.append(
            {
                "institution": user.profile.college,
                "degree": user.profile.degree or "",
                "department": user.profile.department or "",
            }
        )
    resume = ResumeProfile(
        user_id=user.id,
        headline=f"{user.profile.degree or 'Student'} · {user.profile.department or 'CAMPUS 360'}".strip()
        if user.profile
        else "Student",
        summary=user.profile.career_goals or "" if user.profile else "",
        education_json=education,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def _build_resume_response(db: Session, user: User, resume: ResumeProfile) -> ResumeProfileResponse:
    verified_skills: list[dict] = []
    if user.profile and user.profile.target_career_slug:
        _, analysis, _ = run_gap_analysis_for_user(db, user)
        verified_skills = [
            {
                "skill_name": s.skill_name,
                "effective_level": s.effective_level,
                "confidence": s.confidence,
            }
            for s in analysis.skills
            if s.confidence >= 0.8 or s.effective_level >= 2
        ]

    verified_proj_rows = db.execute(
        select(ProjectSubmission, LabProject)
        .join(LabProject, LabProject.id == ProjectSubmission.project_id)
        .where(
            ProjectSubmission.user_id == user.id,
            ProjectSubmission.status == "verified",
        )
    ).all()
    verified_projects = [
        {
            "title": proj.title,
            "discipline": proj.discipline_name,
            "artifact_url": sub.artifact_url,
            "score_percent": sub.score_percent,
        }
        for sub, proj in verified_proj_rows
    ]

    return ResumeProfileResponse(
        full_name=user.full_name,
        email=user.email,
        headline=resume.headline,
        summary=resume.summary,
        education=resume.education_json or [],
        experience=resume.experience_json or [],
        achievements=resume.achievements_json or [],
        verified_skills=verified_skills,
        verified_projects=verified_projects,
        updated_at=resume.updated_at,
    )


@router.get("/resume", response_model=ResumeProfileResponse)
def get_resume(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeProfileResponse:
    resume = _get_or_create_resume(db, current_user)
    return _build_resume_response(db, current_user, resume)


@router.put("/resume", response_model=ResumeProfileResponse)
def update_resume(
    payload: ResumeProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeProfileResponse:
    resume = _get_or_create_resume(db, current_user)
    resume.headline = payload.headline.strip()
    resume.summary = payload.summary.strip()
    resume.education_json = payload.education
    resume.experience_json = payload.experience
    resume.achievements_json = payload.achievements
    db.commit()
    db.refresh(resume)
    return _build_resume_response(db, current_user, resume)


@router.post("/jd-match", response_model=JdMatchResponse)
def match_job_description(
    payload: JdMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JdMatchResponse:
    jd_lower = payload.job_description.lower()
    all_skills = db.scalars(select(Skill)).all()

    ev_by_slug: dict[str, tuple[int, float]] = {}
    if current_user.profile and current_user.profile.target_career_slug:
        _, analysis, _ = run_gap_analysis_for_user(db, current_user)
        ev_by_slug = {s.skill_slug: (s.effective_level, s.confidence) for s in analysis.skills}

    matched: list[dict] = []
    missing: list[dict] = []
    for sk in all_skills:
        tokens = [
            tok.strip().lower()
            for tok in sk.name.replace("&", " ").replace("/", " ").replace("(", " ").replace(")", " ").split()
            if len(tok.strip()) >= 3
        ]
        slug_words = [w for w in sk.slug.split("-") if len(w) >= 3]
        keywords = set(tokens + slug_words)
        if sk.name.lower() in jd_lower or any(kw in jd_lower for kw in keywords):
            eff, conf = ev_by_slug.get(sk.slug, (0, 0.3))
            entry = {
                "skill_slug": sk.slug,
                "skill_name": sk.name,
                "effective_level": eff,
                "confidence": conf,
            }
            if eff >= 2:
                matched.append(entry)
            else:
                missing.append(entry)

    total = len(matched) + len(missing)
    ratio = round((len(matched) / total) * 100.0, 1) if total > 0 else 0.0
    return JdMatchResponse(
        matched_skills=matched,
        missing_skills=missing,
        match_ratio_percent=ratio,
    )


@router.get("/interview-prompts", response_model=list[InterviewPromptResponse])
def list_interview_prompts(
    domain_slug: str | None = Query(default=None),
    prompt_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[InterviewPromptResponse]:
    stmt = select(InterviewPrompt)
    if domain_slug:
        stmt = stmt.where(InterviewPrompt.domain_slug == domain_slug)
    if prompt_type:
        stmt = stmt.where(InterviewPrompt.prompt_type == prompt_type)
    rows = db.scalars(stmt).all()
    return [
        InterviewPromptResponse(
            id=r.id,
            domain_slug=r.domain_slug,
            discipline_name=r.discipline_name,
            prompt_type=r.prompt_type,
            prompt=r.prompt,
            guidance=r.guidance,
            rubric_points=r.rubric_points_json or [],
        )
        for r in rows
    ]


@router.get("/applications", response_model=list[JobApplicationResponse])
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobApplicationResponse]:
    rows = db.scalars(
        select(JobApplication)
        .where(JobApplication.user_id == current_user.id)
        .order_by(JobApplication.created_at.desc())
    ).all()
    return [
        JobApplicationResponse(
            id=r.id,
            company_name=r.company_name,
            role_title=r.role_title,
            career_slug=r.career_slug,
            source_url=r.source_url,
            status=r.status,
            applied_date=r.applied_date,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/applications", response_model=JobApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: JobApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobApplicationResponse:
    app_row = JobApplication(
        user_id=current_user.id,
        company_name=payload.company_name.strip(),
        role_title=payload.role_title.strip(),
        career_slug=payload.career_slug,
        source_url=str(payload.source_url) if payload.source_url else None,
        status=payload.status,
        applied_date=payload.applied_date,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return JobApplicationResponse(
        id=app_row.id,
        company_name=app_row.company_name,
        role_title=app_row.role_title,
        career_slug=app_row.career_slug,
        source_url=app_row.source_url,
        status=app_row.status,
        applied_date=app_row.applied_date,
        notes=app_row.notes,
        created_at=app_row.created_at,
    )


@router.patch("/applications/{app_id}", response_model=JobApplicationResponse)
def update_application(
    app_id: UUID,
    payload: JobApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobApplicationResponse:
    row = db.scalar(
        select(JobApplication).where(
            JobApplication.id == app_id,
            JobApplication.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    if payload.status is not None:
        row.status = payload.status
    if "notes" in payload.model_fields_set:
        row.notes = payload.notes.strip() if payload.notes else None
    if "applied_date" in payload.model_fields_set:
        row.applied_date = payload.applied_date
    db.commit()
    db.refresh(row)
    return JobApplicationResponse(
        id=row.id,
        company_name=row.company_name,
        role_title=row.role_title,
        career_slug=row.career_slug,
        source_url=row.source_url,
        status=row.status,
        applied_date=row.applied_date,
        notes=row.notes,
        created_at=row.created_at,
    )


@router.delete("/applications/{app_id}")
def delete_application(
    app_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.scalar(
        select(JobApplication).where(
            JobApplication.id == app_id,
            JobApplication.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(row)
    db.commit()
    return {"message": "Application deleted"}


# --- Module 05: Placement Preparation Center ---

@router.get("/question-sets", response_model=list[PlacementQuestionSetSummary])
def list_placement_question_sets(
    category: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[PlacementQuestionSetSummary]:
    stmt = (
        select(PlacementQuestionSet)
        .where(PlacementQuestionSet.is_active.is_(True))
        .order_by(PlacementQuestionSet.category, PlacementQuestionSet.title)
    )
    if category:
        stmt = stmt.where(PlacementQuestionSet.category == category.strip())
    if difficulty:
        stmt = stmt.where(PlacementQuestionSet.difficulty == difficulty.strip())
    sets = db.scalars(stmt).all()
    if not sets:
        return []

    counts = dict(
        db.execute(
            select(PlacementQuestion.set_id, func.count(PlacementQuestion.id))
            .where(PlacementQuestion.set_id.in_([s.id for s in sets]))
            .group_by(PlacementQuestion.set_id)
        ).all()
    )
    return [
        PlacementQuestionSetSummary(
            id=s.id,
            slug=s.slug,
            title=s.title,
            category=s.category,
            difficulty=s.difficulty,
            time_limit_minutes=s.time_limit_minutes,
            question_count=int(counts.get(s.id, 0)),
        )
        for s in sets
    ]


@router.get("/question-sets/{set_id}", response_model=PlacementQuestionSetDetail)
def get_placement_question_set(
    set_id: UUID,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlacementQuestionSetDetail:
    """Return questions WITHOUT correct_answer or explanation before submission."""
    qset = db.scalar(
        select(PlacementQuestionSet).where(
            PlacementQuestionSet.id == set_id,
            PlacementQuestionSet.is_active.is_(True),
        )
    )
    if qset is None:
        raise HTTPException(status_code=404, detail="Question set not found.")
    questions = db.scalars(
        select(PlacementQuestion)
        .where(PlacementQuestion.set_id == qset.id)
        .order_by(PlacementQuestion.order_index)
    ).all()
    return PlacementQuestionSetDetail(
        id=qset.id,
        slug=qset.slug,
        title=qset.title,
        category=qset.category,
        difficulty=qset.difficulty,
        time_limit_minutes=qset.time_limit_minutes,
        question_count=len(questions),
        questions=[
            PlacementQuestionPublic(
                id=q.id,
                order_index=q.order_index,
                topic=q.topic,
                question=q.question,
                options=q.options_json,
            )
            for q in questions
        ],
    )


@router.post("/attempts", response_model=PlacementAttemptResponse, status_code=status.HTTP_201_CREATED)
def start_placement_attempt(
    payload: PlacementAttemptStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlacementAttemptResponse:
    qset = db.scalar(
        select(PlacementQuestionSet).where(
            PlacementQuestionSet.id == payload.set_id,
            PlacementQuestionSet.is_active.is_(True),
        )
    )
    if qset is None:
        raise HTTPException(status_code=404, detail="Question set not found.")
    q_count = (
        db.scalar(
            select(func.count(PlacementQuestion.id)).where(PlacementQuestion.set_id == qset.id)
        )
        or 0
    )
    attempt = PlacementAttempt(
        user_id=current_user.id,
        set_id=qset.id,
        total_questions=int(q_count),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return PlacementAttemptResponse(
        id=attempt.id,
        set_id=qset.id,
        set_title=qset.title,
        category=qset.category,
        difficulty=qset.difficulty,
        score=attempt.score,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        started_at=attempt.started_at,
        completed_at=attempt.completed_at,
        feedback=[],
    )


@router.post("/attempts/{attempt_id}/submit", response_model=PlacementAttemptResponse)
def submit_placement_attempt(
    attempt_id: UUID,
    payload: PlacementAttemptSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlacementAttemptResponse:
    """Server-side grading of a placement practice test."""
    attempt = db.scalar(
        select(PlacementAttempt).where(
            PlacementAttempt.id == attempt_id,
            PlacementAttempt.user_id == current_user.id,
        )
    )
    if attempt is None:
        raise HTTPException(status_code=404, detail="Placement attempt not found.")
    if attempt.completed_at is not None:
        raise HTTPException(status_code=409, detail="This placement attempt has already been submitted.")

    qset = db.scalar(select(PlacementQuestionSet).where(PlacementQuestionSet.id == attempt.set_id))
    assert qset is not None
    questions = db.scalars(
        select(PlacementQuestion)
        .where(PlacementQuestion.set_id == qset.id)
        .order_by(PlacementQuestion.order_index)
    ).all()
    if not questions:
        raise HTTPException(status_code=404, detail="No questions configured for this set.")

    answers_by_q = {item.question_id: item.answer for item in payload.answers}
    missing_q = [q.id for q in questions if q.id not in answers_by_q]
    if missing_q:
        raise HTTPException(
            status_code=422,
            detail=f"Please answer all {len(questions)} questions before submitting.",
        )

    correct_count = 0
    feedback: list[PlacementQuestionFeedback] = []
    for q in questions:
        chosen = answers_by_q[q.id]
        is_correct = chosen == q.correct_answer
        if is_correct:
            correct_count += 1
        db.add(
            PlacementResponse(
                attempt_id=attempt.id,
                question_id=q.id,
                answer=chosen,
                is_correct=is_correct,
            )
        )
        feedback.append(
            PlacementQuestionFeedback(
                question_id=q.id,
                order_index=q.order_index,
                topic=q.topic,
                question=q.question,
                selected_answer=chosen,
                correct_answer=q.correct_answer,
                is_correct=is_correct,
                explanation=q.explanation,
            )
        )

    total = len(questions)
    score = round((correct_count / total) * 100.0, 2)
    attempt.correct_count = correct_count
    attempt.total_questions = total
    attempt.score = score
    attempt.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(attempt)

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=35 if score >= 60.0 else 15,
        reason=f"Completed placement test: {qset.title} ({score:.0f}%)",
        reference_type="placement_attempt",
        reference_id=str(attempt.id),
        idempotency_key=f"place_att:{attempt.id}",
    )
    recalculate_readiness_on_event(db, current_user, "placement_test_completed")

    return PlacementAttemptResponse(
        id=attempt.id,
        set_id=qset.id,
        set_title=qset.title,
        category=qset.category,
        difficulty=qset.difficulty,
        score=attempt.score,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        started_at=attempt.started_at,
        completed_at=attempt.completed_at,
        feedback=feedback,
    )


@router.get("/attempts/me", response_model=list[PlacementAttemptResponse])
def list_my_placement_attempts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PlacementAttemptResponse]:
    rows = db.execute(
        select(PlacementAttempt, PlacementQuestionSet)
        .join(PlacementQuestionSet, PlacementQuestionSet.id == PlacementAttempt.set_id)
        .where(PlacementAttempt.user_id == current_user.id)
        .order_by(PlacementAttempt.started_at.desc())
        .limit(50)
    ).all()
    return [
        PlacementAttemptResponse(
            id=att.id,
            set_id=qset.id,
            set_title=qset.title,
            category=qset.category,
            difficulty=qset.difficulty,
            score=att.score,
            correct_count=att.correct_count,
            total_questions=att.total_questions,
            started_at=att.started_at,
            completed_at=att.completed_at,
            feedback=[],
        )
        for att, qset in rows
    ]


@router.get("/analytics/me", response_model=PlacementAnalyticsResponse)
def get_my_placement_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlacementAnalyticsResponse:
    completed = db.execute(
        select(PlacementAttempt, PlacementQuestionSet)
        .join(PlacementQuestionSet, PlacementQuestionSet.id == PlacementAttempt.set_id)
        .where(
            PlacementAttempt.user_id == current_user.id,
            PlacementAttempt.completed_at.is_not(None),
        )
    ).all()

    scores = [float(att.score) for att, _ in completed if att.score is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    best_score = round(max(scores), 1) if scores else 0.0

    cat_scores: dict[str, list[float]] = defaultdict(list)
    for att, qset in completed:
        if att.score is not None:
            cat_scores[qset.category].append(float(att.score))
    category_perf = [
        {
            "category": cat,
            "attempts": len(vals),
            "average_score": round(sum(vals) / len(vals), 1),
        }
        for cat, vals in sorted(cat_scores.items())
    ]

    resp_rows = db.execute(
        select(PlacementQuestion.topic, PlacementResponse.is_correct)
        .join(PlacementQuestion, PlacementQuestion.id == PlacementResponse.question_id)
        .join(PlacementAttempt, PlacementAttempt.id == PlacementResponse.attempt_id)
        .where(PlacementAttempt.user_id == current_user.id)
    ).all()
    topic_totals: dict[str, int] = defaultdict(int)
    topic_correct: dict[str, int] = defaultdict(int)
    for topic, is_corr in resp_rows:
        topic_totals[topic] += 1
        if is_corr:
            topic_correct[topic] += 1
    topic_accuracy = [
        {
            "topic": topic,
            "total": tot,
            "correct": topic_correct[topic],
            "accuracy_percent": round((topic_correct[topic] / tot) * 100.0, 1),
        }
        for topic, tot in sorted(topic_totals.items())
    ]

    coding_solved = (
        db.scalar(
            select(func.count(CodingPracticeLog.id)).where(
                CodingPracticeLog.user_id == current_user.id,
                CodingPracticeLog.status == "solved",
            )
        )
        or 0
    )
    interviews_logged = (
        db.scalar(
            select(func.count(InterviewRecord.id)).where(
                InterviewRecord.user_id == current_user.id
            )
        )
        or 0
    )
    prep_total = (
        db.scalar(
            select(func.count(PreparationTask.id)).where(
                PreparationTask.user_id == current_user.id
            )
        )
        or 0
    )
    prep_done = (
        db.scalar(
            select(func.count(PreparationTask.id)).where(
                PreparationTask.user_id == current_user.id,
                PreparationTask.status == "completed",
            )
        )
        or 0
    )

    return PlacementAnalyticsResponse(
        total_tests_completed=len(completed),
        average_score=avg_score,
        best_score=best_score,
        category_performance=category_perf,
        topic_accuracy=topic_accuracy,
        coding_problems_solved=int(coding_solved),
        interviews_logged=int(interviews_logged),
        prep_tasks_completed=int(prep_done),
        prep_tasks_total=int(prep_total),
    )


@router.post("/interviews", response_model=InterviewRecordResponse, status_code=status.HTTP_201_CREATED)
def create_interview_record(
    payload: InterviewRecordCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewRecordResponse:
    rec = InterviewRecord(
        user_id=current_user.id,
        company=payload.company.strip(),
        role=payload.role.strip(),
        interview_type=payload.interview_type,
        interview_date=payload.interview_date,
        outcome=payload.outcome.strip(),
        notes=payload.notes.strip() if payload.notes else None,
        feedback=payload.feedback.strip() if payload.feedback else None,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return InterviewRecordResponse(
        id=rec.id,
        company=rec.company,
        role=rec.role,
        interview_type=rec.interview_type,
        interview_date=rec.interview_date,
        outcome=rec.outcome,
        notes=rec.notes,
        feedback=rec.feedback,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


@router.get("/interviews/me", response_model=list[InterviewRecordResponse])
def list_my_interview_records(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InterviewRecordResponse]:
    rows = db.scalars(
        select(InterviewRecord)
        .where(InterviewRecord.user_id == current_user.id)
        .order_by(InterviewRecord.interview_date.desc().nulls_last(), InterviewRecord.created_at.desc())
    ).all()
    return [
        InterviewRecordResponse(
            id=r.id,
            company=r.company,
            role=r.role,
            interview_type=r.interview_type,
            interview_date=r.interview_date,
            outcome=r.outcome,
            notes=r.notes,
            feedback=r.feedback,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.patch("/interviews/{record_id}", response_model=InterviewRecordResponse)
def update_interview_record(
    record_id: UUID,
    payload: InterviewRecordUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewRecordResponse:
    rec = db.scalar(
        select(InterviewRecord).where(
            InterviewRecord.id == record_id,
            InterviewRecord.user_id == current_user.id,
        )
    )
    if rec is None:
        raise HTTPException(status_code=404, detail="Interview record not found.")
    if payload.outcome is not None:
        rec.outcome = payload.outcome.strip()
    if "notes" in payload.model_fields_set:
        rec.notes = payload.notes.strip() if payload.notes else None
    if "feedback" in payload.model_fields_set:
        rec.feedback = payload.feedback.strip() if payload.feedback else None
    if "interview_date" in payload.model_fields_set:
        rec.interview_date = payload.interview_date
    db.commit()
    db.refresh(rec)
    return InterviewRecordResponse(
        id=rec.id,
        company=rec.company,
        role=rec.role,
        interview_type=rec.interview_type,
        interview_date=rec.interview_date,
        outcome=rec.outcome,
        notes=rec.notes,
        feedback=rec.feedback,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


@router.delete("/interviews/{record_id}")
def delete_interview_record(
    record_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rec = db.scalar(
        select(InterviewRecord).where(
            InterviewRecord.id == record_id,
            InterviewRecord.user_id == current_user.id,
        )
    )
    if rec is None:
        raise HTTPException(status_code=404, detail="Interview record not found.")
    db.delete(rec)
    db.commit()
    return {"message": "Interview record deleted"}


@router.get("/coding-practice", response_model=list[CodingPracticeResponse])
def list_coding_practice(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CodingPracticeResponse]:
    rows = db.scalars(
        select(CodingPracticeLog)
        .where(CodingPracticeLog.user_id == current_user.id)
        .order_by(CodingPracticeLog.solved_at.desc())
    ).all()
    return [
        CodingPracticeResponse(
            id=r.id,
            platform=r.platform,
            profile_url=r.profile_url,
            topic=r.topic,
            problem_title=r.problem_title,
            difficulty=r.difficulty,
            status=r.status,
            notes=r.notes,
            solved_at=r.solved_at,
        )
        for r in rows
    ]


@router.post("/coding-practice", response_model=CodingPracticeResponse, status_code=status.HTTP_201_CREATED)
def log_coding_practice(
    payload: CodingPracticeCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CodingPracticeResponse:
    row = CodingPracticeLog(
        user_id=current_user.id,
        platform=payload.platform.strip(),
        profile_url=str(payload.profile_url) if payload.profile_url else None,
        topic=payload.topic.strip(),
        problem_title=payload.problem_title.strip(),
        difficulty=payload.difficulty,
        status=payload.status,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    if row.status == "solved":
        record_learning_activity(
            db,
            user_id=current_user.id,
            points=10,
            reason=f"Solved coding problem: {row.problem_title}",
            reference_type="coding_practice",
            reference_id=str(row.id),
            idempotency_key=f"coding:{row.id}",
        )

    return CodingPracticeResponse(
        id=row.id,
        platform=row.platform,
        profile_url=row.profile_url,
        topic=row.topic,
        problem_title=row.problem_title,
        difficulty=row.difficulty,
        status=row.status,
        notes=row.notes,
        solved_at=row.solved_at,
    )


@router.delete("/coding-practice/{log_id}")
def delete_coding_practice(
    log_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.scalar(
        select(CodingPracticeLog).where(
            CodingPracticeLog.id == log_id,
            CodingPracticeLog.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Coding practice log not found.")
    db.delete(row)
    db.commit()
    return {"message": "Coding log deleted"}


@router.get("/companies", response_model=list[CompanyProfileResponse])
def list_company_profiles(db: Session = Depends(get_db)) -> list[CompanyProfileResponse]:
    rows = db.scalars(
        select(CompanyProfile).where(CompanyProfile.is_active.is_(True)).order_by(CompanyProfile.name)
    ).all()
    return [
        CompanyProfileResponse(
            id=c.id,
            slug=c.slug,
            name=c.name,
            industry=c.industry,
            eligibility_criteria=c.eligibility_criteria,
            selection_process=c.selection_process_json or [],
            prep_checklist=c.prep_checklist_json or [],
            target_roles=c.target_roles_json or [],
        )
        for c in rows
    ]


@router.get("/prep-tasks", response_model=list[PreparationTaskResponse])
def list_preparation_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PreparationTaskResponse]:
    rows = db.scalars(
        select(PreparationTask)
        .where(PreparationTask.user_id == current_user.id)
        .order_by(PreparationTask.due_date.asc().nulls_last(), PreparationTask.created_at.desc())
    ).all()
    return [
        PreparationTaskResponse(
            id=t.id,
            company_id=t.company_id,
            title=t.title,
            category=t.category,
            status=t.status,
            due_date=t.due_date,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in rows
    ]


@router.post("/prep-tasks", response_model=PreparationTaskResponse, status_code=status.HTTP_201_CREATED)
def create_preparation_task(
    payload: PreparationTaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreparationTaskResponse:
    row = PreparationTask(
        user_id=current_user.id,
        company_id=payload.company_id,
        title=payload.title.strip(),
        category=payload.category.strip(),
        status="pending",
        due_date=payload.due_date,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return PreparationTaskResponse(
        id=row.id,
        company_id=row.company_id,
        title=row.title,
        category=row.category,
        status=row.status,
        due_date=row.due_date,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.patch("/prep-tasks/{task_id}", response_model=PreparationTaskResponse)
def update_preparation_task(
    task_id: UUID,
    payload: PreparationTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreparationTaskResponse:
    row = db.scalar(
        select(PreparationTask).where(
            PreparationTask.id == task_id,
            PreparationTask.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Preparation task not found.")
    if payload.status is not None:
        row.status = payload.status
    if "due_date" in payload.model_fields_set:
        row.due_date = payload.due_date
    db.commit()
    db.refresh(row)
    return PreparationTaskResponse(
        id=row.id,
        company_id=row.company_id,
        title=row.title,
        category=row.category,
        status=row.status,
        due_date=row.due_date,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.delete("/prep-tasks/{task_id}")
def delete_preparation_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.scalar(
        select(PreparationTask).where(
            PreparationTask.id == task_id,
            PreparationTask.user_id == current_user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Preparation task not found.")
    db.delete(row)
    db.commit()
    return {"message": "Preparation task deleted"}


# --- Module 15: Advanced Placement Ecosystem (Resume Analyzer, Interview Experiences, Mock Interviews, Company Eligibility) ---

ACTION_VERBS = {
    "built",
    "designed",
    "implemented",
    "developed",
    "engineered",
    "optimized",
    "architected",
    "tested",
    "deployed",
    "automated",
    "led",
    "created",
    "improved",
    "reduced",
}


class InterviewExperienceCreateRequest(BaseModel):
    company_id: UUID | None = None
    company_name: str = Field(..., min_length=2, max_length=160)
    role: str = Field(..., min_length=2, max_length=160)
    round_type: str = Field(default="Technical + HR", max_length=48)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    outcome: str = Field(default="selected", pattern="^(selected|shortlisted|rejected|pending)$")
    experience_summary: str = Field(..., min_length=15, max_length=3000)
    tips: str = Field(default="", max_length=1000)
    interview_date: date | None = None


class MockInterviewCreateRequest(BaseModel):
    mentor_id: UUID | None = None
    interviewer_name: str = Field(default="Placement Peer Panel", min_length=2, max_length=160)
    role_target: str = Field(..., min_length=2, max_length=160)
    company_target: str | None = Field(default=None, max_length=160)
    focus_area: str = Field(default="Core CS & Problem Solving", max_length=120)
    scheduled_at: datetime
    duration_minutes: int = Field(default=45, ge=15, le=180)


class MockInterviewUpdateRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(scheduled|completed|cancelled)$")
    feedback: str | None = Field(default=None, max_length=2000)
    rating: int | None = Field(default=None, ge=1, le=5)


@router.get("/resume/quality")
def analyze_resume_quality(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Transparent rule-based resume quality evaluation using persisted profile & evidence data."""
    resume = db.scalar(select(ResumeProfile).where(ResumeProfile.user_id == current_user.id))
    projects = db.scalars(select(StudentProject).where(StudentProject.user_id == current_user.id)).all()
    verified_certs = db.scalars(
        select(Certificate).where(
            Certificate.user_id == current_user.id, Certificate.verification_status == "verified"
        )
    ).all()
    passed_quizzes = db.scalars(
        select(QuizAttempt.id).where(QuizAttempt.user_id == current_user.id, QuizAttempt.passed.is_(True))
    ).all()

    headline = (resume.headline or "") if resume else ""
    summary = (resume.summary or "") if resume else ""
    edu = (resume.education_json or []) if resume else []
    exp = (resume.experience_json or []) if resume else []
    ach = (resume.achievements_json or []) if resume else []

    combined_text = " ".join(
        [headline, summary]
        + [str(item) for item in exp]
        + [str(a) for a in ach]
        + [p.description for p in projects]
    ).lower()

    has_headline = len(headline.strip()) >= 10
    has_summary = len(summary.strip()) >= 60
    has_education = len(edu) >= 1
    has_experience_or_project = len(exp) >= 1 or len(projects) >= 1
    has_metrics = bool(re.search(r"\b\d+(%|x|ms|s|\+|k)?\b", combined_text))
    used_verbs = [v for v in ACTION_VERBS if re.search(rf"\b{v}\b", combined_text)]
    has_action_verbs = len(used_verbs) >= 2
    has_verified_backing = len(verified_certs) >= 1 or len(passed_quizzes) >= 1

    rules = [
        {
            "rule": "Headline & Positioning",
            "passed": has_headline,
            "score": 15 if has_headline else 0,
            "max_score": 15,
            "explanation": "Headline is concise and descriptive." if has_headline else "Add a target-role headline (>= 10 chars).",
        },
        {
            "rule": "Career Summary Depth",
            "passed": has_summary,
            "score": 20 if has_summary else 0,
            "max_score": 20,
            "explanation": f"Summary length: {len(summary.strip())} chars." if has_summary else "Write a clear summary (>= 60 chars) highlighting core domain strengths.",
        },
        {
            "rule": "Education & Experience / Projects",
            "passed": has_education and has_experience_or_project,
            "score": (10 if has_education else 0) + (15 if has_experience_or_project else 0),
            "max_score": 25,
            "explanation": f"{len(edu)} education entries, {len(exp)} experience entries, {len(projects)} mapped projects.",
        },
        {
            "rule": "Quantified Impact Indicators",
            "passed": has_metrics,
            "score": 15 if has_metrics else 0,
            "max_score": 15,
            "explanation": "Contains measurable numbers or outcomes." if has_metrics else "Add quantifiable numbers (latency, users, %, scale) to project/experience bullets.",
        },
        {
            "rule": "Technical Action Verbs",
            "passed": has_action_verbs,
            "score": 15 if has_action_verbs else 0,
            "max_score": 15,
            "explanation": (
                f"Detected strong verbs: {', '.join(sorted(used_verbs)[:5])}."
                if has_action_verbs
                else "Use strong action verbs (built, designed, optimized, implemented, tested)."
            ),
        },
        {
            "rule": "Verified Evidence Alignment",
            "passed": has_verified_backing,
            "score": 10 if has_verified_backing else 0,
            "max_score": 10,
            "explanation": (
                f"Backed by {len(passed_quizzes)} passed skill quizzes and {len(verified_certs)} verified certificates."
                if has_verified_backing
                else "Pass at least one skill verification quiz or verify a certificate to back resume claims."
            ),
        },
    ]
    total_score = sum(r["score"] for r in rules)
    return {
        "overall_score": total_score,
        "rules": rules,
        "disclaimer": "Evaluates deterministic resume structure and evidence alignment, not employer hiring probability.",
    }


@router.get("/interview-experiences")
def list_interview_experiences(
    company: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(InterviewExperience, User)
        .join(User, User.id == InterviewExperience.user_id)
        .order_by(InterviewExperience.created_at.desc())
        .limit(60)
    )
    if difficulty:
        stmt = stmt.where(InterviewExperience.difficulty == difficulty)
    rows = db.execute(stmt).all()
    q_lower = company.strip().lower() if company else None
    result = []
    for exp, u in rows:
        if q_lower and q_lower not in exp.company_name.lower() and q_lower not in exp.role.lower():
            continue
        result.append(
            {
                "id": str(exp.id),
                "company_name": exp.company_name,
                "role": exp.role,
                "round_type": exp.round_type,
                "difficulty": exp.difficulty,
                "outcome": exp.outcome,
                "experience_summary": exp.experience_summary,
                "tips": exp.tips,
                "interview_date": exp.interview_date.isoformat() if exp.interview_date else None,
                "contributor_name": u.full_name,
                "created_at": exp.created_at.isoformat(),
            }
        )
    return result


@router.post("/interview-experiences", status_code=status.HTTP_201_CREATED)
def share_interview_experience(
    payload: InterviewExperienceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    exp = InterviewExperience(
        user_id=current_user.id,
        company_id=payload.company_id,
        company_name=payload.company_name.strip(),
        role=payload.role.strip(),
        round_type=payload.round_type.strip(),
        difficulty=payload.difficulty,
        outcome=payload.outcome,
        experience_summary=payload.experience_summary.strip(),
        tips=payload.tips.strip(),
        interview_date=payload.interview_date,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    record_learning_activity(
        db,
        user_id=current_user.id,
        points=25,
        reason=f"Shared interview experience for {exp.company_name}",
        reference_type="interview_experience",
        reference_id=str(exp.id),
        idempotency_key=f"iv_exp:{exp.id}",
    )
    return {"id": str(exp.id), "company_name": exp.company_name, "role": exp.role}


@router.get("/mock-interviews/me")
def list_my_mock_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(MockInterviewSession)
        .where(
            (MockInterviewSession.user_id == current_user.id)
            | (MockInterviewSession.mentor_id == current_user.id)
        )
        .order_by(MockInterviewSession.scheduled_at.desc())
    ).all()
    return [
        {
            "id": str(m.id),
            "interviewer_name": m.interviewer_name,
            "role_target": m.role_target,
            "company_target": m.company_target,
            "focus_area": m.focus_area,
            "scheduled_at": m.scheduled_at.isoformat(),
            "duration_minutes": m.duration_minutes,
            "status": m.status,
            "feedback": m.feedback,
            "rating": m.rating,
        }
        for m in rows
    ]


@router.post("/mock-interviews", status_code=status.HTTP_201_CREATED)
def schedule_mock_interview(
    payload: MockInterviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    sess = MockInterviewSession(
        user_id=current_user.id,
        mentor_id=payload.mentor_id,
        interviewer_name=payload.interviewer_name.strip(),
        role_target=payload.role_target.strip(),
        company_target=payload.company_target.strip() if payload.company_target else None,
        focus_area=payload.focus_area.strip(),
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        status="scheduled",
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return {"id": str(sess.id), "role_target": sess.role_target, "status": sess.status}


@router.patch("/mock-interviews/{session_id}")
def update_mock_interview(
    session_id: UUID,
    payload: MockInterviewUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    sess = db.scalar(
        select(MockInterviewSession).where(
            MockInterviewSession.id == session_id,
            (MockInterviewSession.user_id == current_user.id)
            | (MockInterviewSession.mentor_id == current_user.id),
        )
    )
    if sess is None:
        raise HTTPException(status_code=404, detail="Mock interview session not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(sess, field, val)
    db.commit()
    return {"id": str(sess.id), "status": sess.status, "rating": sess.rating, "feedback": sess.feedback}


@router.get("/companies/eligibility")
def evaluate_company_eligibility(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    companies = db.scalars(
        select(CompanyProfile).where(CompanyProfile.is_active.is_(True)).order_by(CompanyProfile.name.asc())
    ).all()
    passport = db.scalar(select(SkillPassport).where(SkillPassport.user_id == current_user.id))
    latest_snap = db.scalar(
        select(CareerReadinessSnapshot.total_score)
        .where(CareerReadinessSnapshot.user_id == current_user.id)
        .order_by(CareerReadinessSnapshot.created_at.desc())
        .limit(1)
    )
    readiness = float(latest_snap) if latest_snap is not None else None
    yr = passport.academic_year if passport else None

    out = []
    for c in companies:
        reasons = []
        status_label = "eligible"
        if c.min_academic_year is not None:
            if yr is None:
                status_label = "missing_info"
                reasons.append(f"Set Academic Year in Skill Passport (min year {c.min_academic_year}).")
            elif yr < c.min_academic_year:
                status_label = "ineligible"
                reasons.append(f"Academic Year {yr} < minimum {c.min_academic_year}.")
        if c.min_readiness_score is not None:
            if readiness is None:
                if status_label != "ineligible":
                    status_label = "missing_info"
                reasons.append(f"Calculate Career Readiness Score (min {c.min_readiness_score:.0f}%).")
            elif readiness < c.min_readiness_score:
                status_label = "ineligible"
                reasons.append(f"Readiness Score {readiness:.1f}% < {c.min_readiness_score:.0f}%.")
        out.append(
            {
                "id": str(c.id),
                "slug": c.slug,
                "name": c.name,
                "industry": c.industry,
                "eligibility_criteria": c.eligibility_criteria,
                "eligibility_status": status_label,
                "reasons": reasons or ["All configured eligibility thresholds satisfied."],
                "target_roles": c.target_roles_json or [],
                "prep_checklist": c.prep_checklist_json or [],
            }
        )
    return out
