from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.ecosystem import (
    AuditLog,
    MentorProfile,
    MentorRelationship,
    MentorshipSession,
)
from app.models.user import User
from app.schemas.ecosystem import (
    MentorProfileResponse,
    MentorProfileUpdateRequest,
    MentorRelationshipResponse,
    MentorshipConsentUpdate,
    MentorshipRequestCreate,
    MentorshipRespondRequest,
    SessionCreateRequest,
    SessionFeedbackRequest,
    SessionResponse,
)
from app.services.analysis_service import run_gap_analysis_for_user

router = APIRouter(prefix="/mentors", tags=["mentors"])

MENTOR_ROLES = ("mentor", "faculty", "dept_admin", "institution_admin", "admin", "super_admin")


def _audit(
    db: Session,
    actor: User,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=details or {},
        )
    )


@router.get("", response_model=list[MentorProfileResponse])
def list_mentors(db: Session = Depends(get_db)) -> list[MentorProfileResponse]:
    rows = db.execute(
        select(MentorProfile, User)
        .join(User, User.id == MentorProfile.user_id)
        .where(MentorProfile.is_accepting_requests.is_(True))
        .order_by(User.full_name)
    ).all()
    return [
        MentorProfileResponse(
            user_id=u.id,
            full_name=u.full_name,
            role=u.role,
            headline=mp.headline,
            expertise_domains=mp.expertise_domains_json or [],
            disciplines=mp.disciplines_json or [],
            bio=mp.bio,
            availability_note=mp.availability_note,
            is_accepting_requests=mp.is_accepting_requests,
        )
        for mp, u in rows
    ]


@router.put("/profile", response_model=MentorProfileResponse)
def upsert_mentor_profile(
    payload: MentorProfileUpdateRequest,
    mentor: User = Depends(require_roles(*MENTOR_ROLES)),
    db: Session = Depends(get_db),
) -> MentorProfileResponse:
    mp = db.scalar(select(MentorProfile).where(MentorProfile.user_id == mentor.id))
    if mp is None:
        mp = MentorProfile(user_id=mentor.id, headline=payload.headline)
        db.add(mp)
    mp.headline = payload.headline.strip()
    mp.expertise_domains_json = payload.expertise_domains
    mp.disciplines_json = payload.disciplines
    mp.bio = payload.bio.strip()
    mp.availability_note = payload.availability_note.strip()
    mp.is_accepting_requests = payload.is_accepting_requests
    db.commit()
    db.refresh(mp)
    return MentorProfileResponse(
        user_id=mentor.id,
        full_name=mentor.full_name,
        role=mentor.role,
        headline=mp.headline,
        expertise_domains=mp.expertise_domains_json or [],
        disciplines=mp.disciplines_json or [],
        bio=mp.bio,
        availability_note=mp.availability_note,
        is_accepting_requests=mp.is_accepting_requests,
    )


@router.post("/requests", response_model=MentorRelationshipResponse, status_code=status.HTTP_201_CREATED)
def request_mentorship(
    payload: MentorshipRequestCreate,
    student: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MentorRelationshipResponse:
    mentor_user = db.scalar(select(User).where(User.id == payload.mentor_user_id))
    if mentor_user is None or mentor_user.role not in MENTOR_ROLES:
        raise HTTPException(status_code=404, detail="Mentor or faculty profile not found.")
    if mentor_user.id == student.id:
        raise HTTPException(status_code=422, detail="Cannot request mentorship from yourself.")

    existing = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.student_id == student.id,
            MentorRelationship.mentor_id == mentor_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Mentorship request already exists.")

    rel = MentorRelationship(
        student_id=student.id,
        mentor_id=mentor_user.id,
        status="pending",
        consent_granted=payload.consent_granted,
        consent_granted_at=datetime.now(timezone.utc) if payload.consent_granted else None,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(rel)
    db.flush()
    _audit(
        db,
        student,
        "mentorship_requested",
        "mentor_relationship",
        str(rel.id),
        {"consent_granted": payload.consent_granted},
    )
    db.commit()
    db.refresh(rel)
    return MentorRelationshipResponse(
        id=rel.id,
        student_id=student.id,
        student_name=student.full_name,
        mentor_id=mentor_user.id,
        mentor_name=mentor_user.full_name,
        status=rel.status,
        consent_granted=rel.consent_granted,
        notes=rel.notes,
        created_at=rel.created_at,
    )


@router.get("/relationships", response_model=list[MentorRelationshipResponse])
def list_my_relationships(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MentorRelationshipResponse]:
    rels = db.scalars(
        select(MentorRelationship).where(
            (MentorRelationship.student_id == current_user.id)
            | (MentorRelationship.mentor_id == current_user.id)
        )
    ).all()
    user_ids = {r.student_id for r in rels} | {r.mentor_id for r in rels}
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(user_ids))).all()} if user_ids else {}
    return [
        MentorRelationshipResponse(
            id=r.id,
            student_id=r.student_id,
            student_name=users[r.student_id].full_name if r.student_id in users else "Student",
            mentor_id=r.mentor_id,
            mentor_name=users[r.mentor_id].full_name if r.mentor_id in users else "Mentor",
            status=r.status,
            consent_granted=r.consent_granted,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rels
    ]


@router.post("/relationships/{relationship_id}/respond", response_model=MentorRelationshipResponse)
def respond_mentorship_request(
    relationship_id: UUID,
    payload: MentorshipRespondRequest,
    mentor: User = Depends(require_roles(*MENTOR_ROLES)),
    db: Session = Depends(get_db),
) -> MentorRelationshipResponse:
    rel = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.id == relationship_id,
            MentorRelationship.mentor_id == mentor.id,
        )
    )
    if rel is None:
        raise HTTPException(status_code=404, detail="Mentorship relationship not found.")
    rel.status = payload.decision
    _audit(db, mentor, f"mentorship_{payload.decision}", "mentor_relationship", str(rel.id))
    db.commit()
    db.refresh(rel)
    student = db.scalar(select(User).where(User.id == rel.student_id))
    return MentorRelationshipResponse(
        id=rel.id,
        student_id=rel.student_id,
        student_name=student.full_name if student else "Student",
        mentor_id=mentor.id,
        mentor_name=mentor.full_name,
        status=rel.status,
        consent_granted=rel.consent_granted,
        notes=rel.notes,
        created_at=rel.created_at,
    )


@router.post("/relationships/{relationship_id}/consent", response_model=MentorRelationshipResponse)
def update_student_consent(
    relationship_id: UUID,
    payload: MentorshipConsentUpdate,
    student: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MentorRelationshipResponse:
    rel = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.id == relationship_id,
            MentorRelationship.student_id == student.id,
        )
    )
    if rel is None:
        raise HTTPException(status_code=404, detail="Mentorship relationship not found.")
    rel.consent_granted = payload.consent_granted
    rel.consent_granted_at = datetime.now(timezone.utc) if payload.consent_granted else None
    if not payload.consent_granted and rel.status == "active":
        rel.status = "revoked"
    _audit(
        db,
        student,
        "mentor_consent_updated",
        "mentor_relationship",
        str(rel.id),
        {"consent_granted": payload.consent_granted},
    )
    db.commit()
    db.refresh(rel)
    mentor = db.scalar(select(User).where(User.id == rel.mentor_id))
    return MentorRelationshipResponse(
        id=rel.id,
        student_id=student.id,
        student_name=student.full_name,
        mentor_id=rel.mentor_id,
        mentor_name=mentor.full_name if mentor else "Mentor",
        status=rel.status,
        consent_granted=rel.consent_granted,
        notes=rel.notes,
        created_at=rel.created_at,
    )


@router.get("/students/{student_id}/progress")
def view_consented_student_progress(
    student_id: UUID,
    mentor: User = Depends(require_roles(*MENTOR_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    rel = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.student_id == student_id,
            MentorRelationship.mentor_id == mentor.id,
            MentorRelationship.status == "active",
            MentorRelationship.consent_granted.is_(True),
        )
    )
    if rel is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student has not granted active mentorship consent for progress access.",
        )
    student = db.scalar(select(User).where(User.id == student_id))
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")

    career, analysis, _ = run_gap_analysis_for_user(db, student)
    _audit(db, mentor, "mentor_viewed_student_progress", "user", str(student.id))
    db.commit()
    return {
        "student_id": str(student.id),
        "student_name": student.full_name,
        "career_title": career.title,
        "claimed_coverage": analysis.claimed_coverage,
        "evidenced_coverage": analysis.evidenced_coverage,
        "top_gaps": [s.skill_name for s in analysis.prioritized_gaps[:5]],
    }


@router.post("/relationships/{relationship_id}/sessions", response_model=SessionResponse, status_code=201)
def schedule_session(
    relationship_id: UUID,
    payload: SessionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionResponse:
    rel = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.id == relationship_id,
            MentorRelationship.status == "active",
            (MentorRelationship.student_id == current_user.id)
            | (MentorRelationship.mentor_id == current_user.id),
        )
    )
    if rel is None:
        raise HTTPException(status_code=404, detail="Active mentorship relationship not found.")
    sess = MentorshipSession(
        relationship_id=rel.id,
        scheduled_for=payload.scheduled_for,
        topic=payload.topic.strip(),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return SessionResponse(
        id=sess.id,
        relationship_id=sess.relationship_id,
        scheduled_for=sess.scheduled_for,
        topic=sess.topic,
        feedback_notes=sess.feedback_notes,
        status=sess.status,
    )


@router.post("/sessions/{session_id}/feedback", response_model=SessionResponse)
def add_session_feedback(
    session_id: UUID,
    payload: SessionFeedbackRequest,
    mentor: User = Depends(require_roles(*MENTOR_ROLES)),
    db: Session = Depends(get_db),
) -> SessionResponse:
    sess = db.scalar(select(MentorshipSession).where(MentorshipSession.id == session_id))
    if sess is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    rel = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.id == sess.relationship_id,
            MentorRelationship.mentor_id == mentor.id,
        )
    )
    if rel is None:
        raise HTTPException(status_code=403, detail="Not authorized for this mentorship session.")
    sess.feedback_notes = payload.feedback_notes.strip()
    sess.status = payload.status
    db.commit()
    db.refresh(sess)
    return SessionResponse(
        id=sess.id,
        relationship_id=sess.relationship_id,
        scheduled_for=sess.scheduled_for,
        topic=sess.topic,
        feedback_notes=sess.feedback_notes,
        status=sess.status,
    )
