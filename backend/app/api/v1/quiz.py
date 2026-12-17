from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.limiter import limiter
from app.db.session import get_db
from app.engine.competency import QUIZ_PASS_THRESHOLD
from app.models.assessment import QuizAttempt, QuizQuestion, SkillEvidence
from app.models.career import Skill
from app.models.user import User
from app.schemas.quiz import (
    QuizAttemptSummary,
    QuizQuestionFeedback,
    QuizQuestionPublic,
    QuizSubmitRequest,
    QuizSubmitResponse,
    RecalculationDiffResponse,
    SkillQuizResponse,
)
from app.services.achievement_service import record_learning_activity
from app.services.analysis_service import (
    record_recalculation_snapshot,
    run_gap_analysis_for_user,
)
from app.services.career_intelligence_service import recalculate_readiness_on_event

router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.get("/{skill_slug}", response_model=SkillQuizResponse)
def get_skill_quiz(
    skill_slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SkillQuizResponse:
    skill = db.scalar(select(Skill).where(Skill.slug == skill_slug))
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")

    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.skill_id == skill.id)
        .order_by(QuizQuestion.order_index)
    ).all()

    attempts = db.scalars(
        select(QuizAttempt)
        .where(
            QuizAttempt.user_id == current_user.id,
            QuizAttempt.skill_id == skill.id,
        )
        .order_by(QuizAttempt.created_at.desc())
        .limit(5)
    ).all()

    # Never expose correct_index or explanation before submission
    return SkillQuizResponse(
        skill_slug=skill.slug,
        skill_name=skill.name,
        passing_threshold=QUIZ_PASS_THRESHOLD,
        questions=[
            QuizQuestionPublic(
                id=q.id,
                order_index=q.order_index,
                prompt=q.prompt,
                options=q.options_json,
            )
            for q in questions
        ],
        recent_attempts=[
            QuizAttemptSummary(
                id=a.id,
                score_percent=a.score_percent,
                correct_count=a.correct_count,
                total_questions=a.total_questions,
                passed=a.passed,
                created_at=a.created_at,
            )
            for a in attempts
        ],
    )


@router.post("/{skill_slug}/submit", response_model=QuizSubmitResponse)
@limiter.limit("20/minute")
def submit_skill_quiz(
    request: Request,
    skill_slug: str,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizSubmitResponse:
    skill = db.scalar(select(Skill).where(Skill.slug == skill_slug))
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")

    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.skill_id == skill.id)
        .order_by(QuizQuestion.order_index)
    ).all()
    if not questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No quiz questions configured for this skill.",
        )

    if len(payload.answers) != len(questions):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Expected {len(questions)} answers, received {len(payload.answers)}.",
        )

    for ans in payload.answers:
        if ans < 0 or ans > 3:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Each answer choice index must be between 0 and 3.",
            )

    before = None
    if current_user.profile and current_user.profile.target_career_slug:
        _, before, _ = run_gap_analysis_for_user(db, current_user)

    correct_count = 0
    feedback: list[QuizQuestionFeedback] = []
    for q, selected in zip(questions, payload.answers, strict=True):
        is_correct = selected == q.correct_index
        if is_correct:
            correct_count += 1
        feedback.append(
            QuizQuestionFeedback(
                order_index=q.order_index,
                prompt=q.prompt,
                selected_index=selected,
                correct_index=q.correct_index,
                is_correct=is_correct,
                explanation=q.explanation,
            )
        )

    total = len(questions)
    score_percent = round((correct_count / total) * 100.0, 2)
    passed = score_percent >= QUIZ_PASS_THRESHOLD

    attempt = QuizAttempt(
        user_id=current_user.id,
        skill_id=skill.id,
        score_percent=score_percent,
        correct_count=correct_count,
        total_questions=total,
        passed=passed,
        answers_json=payload.answers,
    )
    db.add(attempt)

    if passed:
        existing_ev = db.scalar(
            select(SkillEvidence).where(
                SkillEvidence.user_id == current_user.id,
                SkillEvidence.skill_id == skill.id,
                SkillEvidence.evidence_type == "quiz_passed",
            )
        )
        if existing_ev is None:
            db.add(
                SkillEvidence(
                    user_id=current_user.id,
                    skill_id=skill.id,
                    evidence_type="quiz_passed",
                    title=f"Passed {skill.name} quiz ({score_percent:.0f}%)",
                    is_demo=False,
                )
            )
        else:
            existing_ev.title = f"Passed {skill.name} quiz ({score_percent:.0f}%)"

    db.commit()
    db.refresh(attempt)

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=25 if passed else 10,
        reason=f"Completed {skill.name} quiz ({score_percent:.0f}%)",
        reference_type="quiz_attempt",
        reference_id=str(attempt.id),
        idempotency_key=f"quiz:{attempt.id}",
    )

    diff_resp = None
    if before is not None:
        _, diff = record_recalculation_snapshot(
            db,
            current_user,
            before,
            event_type="quiz_submitted",
            event_summary=f"Scored {score_percent:.0f}% on {skill.name} quiz ({'passed' if passed else 'needs review'})",
        )
        if diff is not None:
            diff_resp = RecalculationDiffResponse(**diff.__dict__)

    recalculate_readiness_on_event(db, current_user, "quiz_submitted")

    return QuizSubmitResponse(
        attempt=QuizAttemptSummary(
            id=attempt.id,
            score_percent=attempt.score_percent,
            correct_count=attempt.correct_count,
            total_questions=attempt.total_questions,
            passed=attempt.passed,
            created_at=attempt.created_at,
        ),
        feedback=feedback,
        diff=diff_resp,
    )
