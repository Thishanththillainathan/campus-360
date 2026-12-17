from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.career import Skill
from app.models.ecosystem import (
    AuditLog,
    MentorProfile,
    MentorRelationship,
    MentorSkill,
    MentorshipFeedback,
    MentorshipSession,
)
from app.models.user import User
from app.schemas.mentorship import (
    PeerMentorProfileResponse,
    PeerMentorProfileUpsertRequest,
    PeerMentorSkillItem,
    PeerMentorshipFeedbackCreate,
    PeerMentorshipFeedbackItem,
    PeerMentorshipRequestCreate,
    PeerMentorshipRequestDecision,
    PeerMentorshipRequestResponse,
    PeerMentorshipSessionCreate,
    PeerMentorshipSessionResponse,
    PeerMentorshipSessionUpdate,
)

router = APIRouter(prefix="/mentorship", tags=["mentorship"])


def _build_mentor_responses(
    db: Session, rows: list[tuple[MentorProfile, User]]
) -> list[PeerMentorProfileResponse]:
    if not rows:
        return []
    mp_ids = [mp.id for mp, _ in rows]
    mentor_user_ids = [u.id for _, u in rows]

    skill_rows = db.execute(
        select(MentorSkill.mentor_id, Skill)
        .join(Skill, Skill.id == MentorSkill.skill_id)
        .where(MentorSkill.mentor_id.in_(mp_ids))
        .order_by(Skill.name)
    ).all()
    skills_by_mp: dict[UUID, list[PeerMentorSkillItem]] = defaultdict(list)
    for mp_id, sk in skill_rows:
        skills_by_mp[mp_id].append(
            PeerMentorSkillItem(skill_id=sk.id, skill_slug=sk.slug, skill_name=sk.name)
        )

    # Aggregate ratings & completed session counts
    sess_rows = db.execute(
        select(MentorshipSession, MentorRelationship.mentor_id)
        .join(MentorRelationship, MentorRelationship.id == MentorshipSession.relationship_id)
        .where(MentorRelationship.mentor_id.in_(mentor_user_ids))
    ).all()
    completed_by_mentor: dict[UUID, int] = defaultdict(int)
    sess_to_mentor: dict[UUID, UUID] = {}
    for sess, m_uid in sess_rows:
        sess_to_mentor[sess.id] = m_uid
        if sess.status == "completed":
            completed_by_mentor[m_uid] += 1

    ratings_by_mentor: dict[UUID, list[int]] = defaultdict(list)
    if sess_to_mentor:
        fb_rows = db.scalars(
            select(MentorshipFeedback).where(
                MentorshipFeedback.session_id.in_(list(sess_to_mentor.keys()))
            )
        ).all()
        for fb in fb_rows:
            m_uid = sess_to_mentor.get(fb.session_id)
            if m_uid is not None:
                ratings_by_mentor[m_uid].append(fb.rating)

    result: list[PeerMentorProfileResponse] = []
    for mp, u in rows:
        r_list = ratings_by_mentor.get(u.id, [])
        avg_rating = round(sum(r_list) / len(r_list), 2) if r_list else None
        result.append(
            PeerMentorProfileResponse(
                id=mp.id,
                user_id=u.id,
                full_name=u.full_name,
                role=u.role,
                headline=mp.headline,
                bio=mp.bio,
                experience=mp.experience,
                interests=mp.interests,
                availability_note=mp.availability_note,
                is_accepting_requests=mp.is_accepting_requests,
                is_peer_mentor=mp.is_peer_mentor,
                status=mp.status,
                skills=skills_by_mp.get(mp.id, []),
                average_rating=avg_rating,
                completed_sessions=completed_by_mentor.get(u.id, 0),
            )
        )
    return result


@router.get("/mentors", response_model=list[PeerMentorProfileResponse])
def discover_mentors(
    skill_slug: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[PeerMentorProfileResponse]:
    rows = db.execute(
        select(MentorProfile, User)
        .join(User, User.id == MentorProfile.user_id)
        .where(
            User.is_active.is_(True),
            MentorProfile.is_accepting_requests.is_(True),
            MentorProfile.status == "active",
        )
        .order_by(User.full_name)
    ).all()

    q_lower = q.strip().lower() if q else None
    if q_lower:
        rows = [
            (mp, u)
            for mp, u in rows
            if q_lower in u.full_name.lower()
            or q_lower in mp.headline.lower()
            or q_lower in mp.bio.lower()
            or (mp.interests and q_lower in mp.interests.lower())
        ]

    responses = _build_mentor_responses(db, list(rows))
    if skill_slug:
        target = skill_slug.strip().lower()
        responses = [r for r in responses if any(sk.skill_slug == target for sk in r.skills)]
    return responses


def _upsert_peer_profile(
    db: Session, current_user: User, payload: PeerMentorProfileUpsertRequest
) -> PeerMentorProfileResponse:
    mp = db.scalar(select(MentorProfile).where(MentorProfile.user_id == current_user.id))
    if mp is None:
        mp = MentorProfile(
            user_id=current_user.id,
            headline=payload.headline.strip(),
            is_peer_mentor=True,
        )
        db.add(mp)
        db.flush()

    mp.headline = payload.headline.strip()
    mp.bio = payload.bio.strip()
    mp.experience = payload.experience.strip() if payload.experience else None
    mp.interests = payload.interests.strip() if payload.interests else None
    mp.availability_note = payload.availability_note.strip()
    mp.is_accepting_requests = payload.is_accepting_requests
    mp.is_peer_mentor = True
    mp.status = payload.status

    clean_slugs = list(dict.fromkeys(s.strip().lower() for s in payload.skill_slugs if s.strip()))
    skills = (
        db.scalars(select(Skill).where(Skill.slug.in_(clean_slugs))).all() if clean_slugs else []
    )
    by_slug = {s.slug: s for s in skills}
    missing = [s for s in clean_slugs if s not in by_slug]
    if missing:
        db.rollback()
        raise HTTPException(status_code=404, detail=f"Unknown skill slug(s): {', '.join(missing)}")

    for old_ms in db.scalars(select(MentorSkill).where(MentorSkill.mentor_id == mp.id)).all():
        db.delete(old_ms)
    db.flush()
    for slug in clean_slugs:
        db.add(MentorSkill(mentor_id=mp.id, skill_id=by_slug[slug].id))

    db.commit()
    db.refresh(mp)
    return _build_mentor_responses(db, [(mp, current_user)])[0]


@router.post("/profile", response_model=PeerMentorProfileResponse, status_code=status.HTTP_201_CREATED)
def create_peer_mentor_profile(
    payload: PeerMentorProfileUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorProfileResponse:
    return _upsert_peer_profile(db, current_user, payload)


@router.patch("/profile", response_model=PeerMentorProfileResponse)
def update_peer_mentor_profile(
    payload: PeerMentorProfileUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorProfileResponse:
    return _upsert_peer_profile(db, current_user, payload)


@router.post(
    "/requests",
    response_model=PeerMentorshipRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_peer_mentorship_request(
    payload: PeerMentorshipRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorshipRequestResponse:
    if payload.mentor_user_id == current_user.id:
        raise HTTPException(status_code=422, detail="Cannot request mentorship from yourself.")

    mentor_profile = db.scalar(
        select(MentorProfile).where(
            MentorProfile.user_id == payload.mentor_user_id,
            MentorProfile.is_accepting_requests.is_(True),
        )
    )
    if mentor_profile is None:
        raise HTTPException(status_code=404, detail="Mentor profile not found or not accepting requests.")

    mentor_user = db.scalar(select(User).where(User.id == payload.mentor_user_id))
    if mentor_user is None:
        raise HTTPException(status_code=404, detail="Mentor user not found.")

    existing = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.student_id == current_user.id,
            MentorRelationship.mentor_id == mentor_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Mentorship request already exists.")

    rel = MentorRelationship(
        student_id=current_user.id,
        mentor_id=mentor_user.id,
        status="pending",
        consent_granted=payload.consent_granted,
        consent_granted_at=datetime.now(timezone.utc) if payload.consent_granted else None,
        learning_objectives=payload.learning_objectives.strip(),
        notes=payload.message.strip() if payload.message else None,
    )
    db.add(rel)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            action="peer_mentorship_requested",
            resource_type="mentor_relationship",
            resource_id=str(rel.id),
            details_json={"consent_granted": payload.consent_granted},
        )
    )
    db.commit()
    db.refresh(rel)
    return PeerMentorshipRequestResponse(
        id=rel.id,
        student_id=rel.student_id,
        student_name=current_user.full_name,
        mentor_id=rel.mentor_id,
        mentor_name=mentor_user.full_name,
        status=rel.status,
        consent_granted=rel.consent_granted,
        learning_objectives=rel.learning_objectives,
        notes=rel.notes,
        created_at=rel.created_at,
    )


@router.get("/requests/me", response_model=list[PeerMentorshipRequestResponse])
def list_my_mentorship_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PeerMentorshipRequestResponse]:
    rels = db.scalars(
        select(MentorRelationship)
        .where(
            (MentorRelationship.student_id == current_user.id)
            | (MentorRelationship.mentor_id == current_user.id)
        )
        .order_by(MentorRelationship.created_at.desc())
    ).all()
    uids = {r.student_id for r in rels} | {r.mentor_id for r in rels}
    names = (
        {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(uids))).all()}
        if uids
        else {}
    )
    return [
        PeerMentorshipRequestResponse(
            id=r.id,
            student_id=r.student_id,
            student_name=names.get(r.student_id, "Student"),
            mentor_id=r.mentor_id,
            mentor_name=names.get(r.mentor_id, "Mentor"),
            status=r.status,
            consent_granted=r.consent_granted,
            learning_objectives=r.learning_objectives,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rels
    ]


@router.patch("/requests/{request_id}", response_model=PeerMentorshipRequestResponse)
def respond_to_mentorship_request(
    request_id: UUID,
    payload: PeerMentorshipRequestDecision,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorshipRequestResponse:
    rel = db.scalar(select(MentorRelationship).where(MentorRelationship.id == request_id))
    if rel is None:
        raise HTTPException(status_code=404, detail="Mentorship request not found.")
    if rel.mentor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the requested mentor can approve or decline.")

    rel.status = payload.status
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            action=f"peer_mentorship_{payload.status}",
            resource_type="mentor_relationship",
            resource_id=str(rel.id),
        )
    )
    db.commit()
    db.refresh(rel)
    student = db.scalar(select(User).where(User.id == rel.student_id))
    return PeerMentorshipRequestResponse(
        id=rel.id,
        student_id=rel.student_id,
        student_name=student.full_name if student else "Student",
        mentor_id=rel.mentor_id,
        mentor_name=current_user.full_name,
        status=rel.status,
        consent_granted=rel.consent_granted,
        learning_objectives=rel.learning_objectives,
        notes=rel.notes,
        created_at=rel.created_at,
    )


def _session_responses(
    db: Session, rows: list[tuple[MentorshipSession, MentorRelationship]]
) -> list[PeerMentorshipSessionResponse]:
    if not rows:
        return []
    uids = {rel.student_id for _, rel in rows} | {rel.mentor_id for _, rel in rows}
    sess_ids = [s.id for s, _ in rows]

    fb_rows = db.execute(
        select(MentorshipFeedback, User.full_name)
        .join(User, User.id == MentorshipFeedback.author_id)
        .where(MentorshipFeedback.session_id.in_(sess_ids))
        .order_by(MentorshipFeedback.created_at.desc())
    ).all()
    fb_by_sess: dict[UUID, list[PeerMentorshipFeedbackItem]] = defaultdict(list)
    for fb, aname in fb_rows:
        uids.add(fb.author_id)
        fb_by_sess[fb.session_id].append(
            PeerMentorshipFeedbackItem(
                id=fb.id,
                session_id=fb.session_id,
                author_id=fb.author_id,
                author_name=aname,
                rating=fb.rating,
                comments=fb.comments,
                created_at=fb.created_at,
            )
        )

    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(uids))).all()}
    return [
        PeerMentorshipSessionResponse(
            id=s.id,
            request_id=rel.id,
            student_id=rel.student_id,
            student_name=names.get(rel.student_id, "Student"),
            mentor_id=rel.mentor_id,
            mentor_name=names.get(rel.mentor_id, "Mentor"),
            scheduled_at=s.scheduled_for,
            topic=s.topic,
            duration_minutes=s.duration_minutes,
            status=s.status,
            meeting_notes=s.meeting_notes or s.feedback_notes,
            feedback=fb_by_sess.get(s.id, []),
            created_at=s.created_at,
        )
        for s, rel in rows
    ]


@router.post(
    "/sessions",
    response_model=PeerMentorshipSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def schedule_mentorship_session(
    payload: PeerMentorshipSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorshipSessionResponse:
    rel = db.scalar(
        select(MentorRelationship).where(
            MentorRelationship.id == payload.request_id,
            MentorRelationship.status == "active",
            (MentorRelationship.student_id == current_user.id)
            | (MentorRelationship.mentor_id == current_user.id),
        )
    )
    if rel is None:
        raise HTTPException(
            status_code=404, detail="Active mentorship relationship not found for session."
        )
    sess = MentorshipSession(
        relationship_id=rel.id,
        scheduled_for=payload.scheduled_at,
        topic=payload.topic.strip(),
        duration_minutes=payload.duration_minutes,
        meeting_notes=payload.meeting_notes.strip() if payload.meeting_notes else None,
        status="scheduled",
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return _session_responses(db, [(sess, rel)])[0]


@router.get("/sessions/me", response_model=list[PeerMentorshipSessionResponse])
def list_my_mentorship_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PeerMentorshipSessionResponse]:
    rows = db.execute(
        select(MentorshipSession, MentorRelationship)
        .join(MentorRelationship, MentorRelationship.id == MentorshipSession.relationship_id)
        .where(
            (MentorRelationship.student_id == current_user.id)
            | (MentorRelationship.mentor_id == current_user.id)
        )
        .order_by(MentorshipSession.scheduled_for.desc())
    ).all()
    return _session_responses(db, list(rows))


@router.patch("/sessions/{session_id}", response_model=PeerMentorshipSessionResponse)
def update_mentorship_session(
    session_id: UUID,
    payload: PeerMentorshipSessionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorshipSessionResponse:
    row = db.execute(
        select(MentorshipSession, MentorRelationship)
        .join(MentorRelationship, MentorRelationship.id == MentorshipSession.relationship_id)
        .where(MentorshipSession.id == session_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Mentorship session not found.")
    sess, rel = row
    if current_user.id not in (rel.student_id, rel.mentor_id):
        raise HTTPException(status_code=403, detail="Not authorized for this session.")

    sess.status = payload.status
    if payload.meeting_notes is not None:
        sess.meeting_notes = payload.meeting_notes.strip()
    db.commit()
    db.refresh(sess)
    return _session_responses(db, [(sess, rel)])[0]


@router.post(
    "/feedback",
    response_model=PeerMentorshipFeedbackItem,
    status_code=status.HTTP_201_CREATED,
)
def submit_mentorship_feedback(
    payload: PeerMentorshipFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerMentorshipFeedbackItem:
    row = db.execute(
        select(MentorshipSession, MentorRelationship)
        .join(MentorRelationship, MentorRelationship.id == MentorshipSession.relationship_id)
        .where(MentorshipSession.id == payload.session_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Mentorship session not found.")
    sess, rel = row
    if current_user.id not in (rel.student_id, rel.mentor_id):
        raise HTTPException(status_code=403, detail="Only session participants can submit feedback.")

    existing = db.scalar(
        select(MentorshipFeedback).where(
            MentorshipFeedback.session_id == sess.id,
            MentorshipFeedback.author_id == current_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="You have already submitted feedback for this session.")

    fb = MentorshipFeedback(
        session_id=sess.id,
        author_id=current_user.id,
        rating=payload.rating,
        comments=payload.comments.strip(),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return PeerMentorshipFeedbackItem(
        id=fb.id,
        session_id=fb.session_id,
        author_id=fb.author_id,
        author_name=current_user.full_name,
        rating=fb.rating,
        comments=fb.comments,
        created_at=fb.created_at,
    )
