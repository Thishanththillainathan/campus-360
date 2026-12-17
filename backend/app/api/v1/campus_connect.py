"""API routes for Module 13: Campus Connect (Events, Clubs, Announcements, Team Contributions)."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.campus_and_learning import (
    CampusEvent,
    CommunityAnnouncement,
    EventRegistration,
    TeamContribution,
)
from app.models.ecosystem import AuditLog, CommunityGroup, GroupMembership
from app.models.teams import StudentTeam, TeamMember
from app.models.user import User
from app.services.achievement_service import record_learning_activity

router = APIRouter(prefix="/campus", tags=["campus-connect"])

ADMIN_ROLES = ("admin", "super_admin", "institution_admin", "campus_admin", "dept_admin", "faculty")


class CampusEventCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(default="workshop", max_length=48)
    organizer: str = Field(default="Campus Student Affairs", max_length=160)
    location: str = Field(default="Main Auditorium", max_length=160)
    description: str = Field(default="", max_length=2000)
    event_date: datetime
    end_date: datetime | None = None
    capacity: int = Field(default=100, ge=5, le=5000)


class CampusEventUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    location: str | None = Field(default=None, max_length=160)
    is_active: bool | None = None
    capacity: int | None = Field(default=None, ge=5, le=5000)


class ClubCreateRequest(BaseModel):
    slug: str = Field(..., min_length=3, max_length=100)
    name: str = Field(..., min_length=3, max_length=160)
    group_type: str = Field(default="club", pattern="^(club|study_group|community|project_team)$")
    category: str = Field(default="technical", max_length=60)
    join_policy: str = Field(default="open", pattern="^(open|approval)$")
    description: str = Field(..., min_length=10, max_length=1500)


class MembershipDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(active|rejected)$")


class AnnouncementCreateRequest(BaseModel):
    group_id: UUID | None = None
    title: str = Field(..., min_length=3, max_length=200)
    body: str = Field(..., min_length=5, max_length=2000)
    is_pinned: bool = False


class TeamContributionRequest(BaseModel):
    summary: str = Field(..., min_length=5, max_length=280)
    hours_logged: float = Field(default=1.0, ge=0.25, le=100.0)
    milestone: str | None = Field(default=None, max_length=120)


# --- Campus Events ---

@router.get("/events")
def list_campus_events(
    category: str | None = Query(default=None),
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = select(CampusEvent).order_by(CampusEvent.event_date.asc())
    if not include_inactive:
        stmt = stmt.where(CampusEvent.is_active.is_(True))
    if category:
        stmt = stmt.where(CampusEvent.category == category)
    events = db.scalars(stmt).all()

    reg_counts_rows = db.execute(
        select(EventRegistration.event_id, func.count(EventRegistration.id))
        .where(EventRegistration.status != "cancelled")
        .group_by(EventRegistration.event_id)
    ).all()
    reg_counts = {eid: int(cnt) for eid, cnt in reg_counts_rows}

    my_regs = {
        r.event_id: r.status
        for r in db.scalars(
            select(EventRegistration).where(EventRegistration.user_id == current_user.id)
        ).all()
    }

    return [
        {
            "id": str(ev.id),
            "title": ev.title,
            "category": ev.category,
            "organizer": ev.organizer,
            "location": ev.location,
            "description": ev.description,
            "event_date": ev.event_date.isoformat(),
            "end_date": ev.end_date.isoformat() if ev.end_date else None,
            "capacity": ev.capacity,
            "registered_count": reg_counts.get(ev.id, 0),
            "my_registration_status": my_regs.get(ev.id),
            "is_active": ev.is_active,
        }
        for ev in events
    ]


@router.get("/events/my-history")
def my_event_participation_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(EventRegistration, CampusEvent)
        .join(CampusEvent, CampusEvent.id == EventRegistration.event_id)
        .where(EventRegistration.user_id == current_user.id)
        .order_by(CampusEvent.event_date.desc())
    ).all()
    return [
        {
            "registration_id": str(reg.id),
            "event_id": str(ev.id),
            "title": ev.title,
            "category": ev.category,
            "organizer": ev.organizer,
            "location": ev.location,
            "event_date": ev.event_date.isoformat(),
            "status": reg.status,
            "registered_at": reg.registered_at.isoformat(),
        }
        for reg, ev in rows
    ]


@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_campus_event(
    payload: CampusEventCreateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    ev = CampusEvent(
        title=payload.title.strip(),
        category=payload.category.strip(),
        organizer=payload.organizer.strip(),
        location=payload.location.strip(),
        description=payload.description.strip(),
        event_date=payload.event_date,
        end_date=payload.end_date,
        capacity=payload.capacity,
        created_by=actor.id,
        is_active=True,
    )
    db.add(ev)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="campus_event_created",
            resource_type="campus_event",
            resource_id=str(ev.id),
            institution_id=actor.institution_id,
            details_json={"title": ev.title},
        )
    )
    db.commit()
    db.refresh(ev)
    return {"id": str(ev.id), "title": ev.title, "event_date": ev.event_date.isoformat()}


@router.patch("/events/{event_id}")
def update_campus_event(
    event_id: UUID,
    payload: CampusEventUpdateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    ev = db.scalar(select(CampusEvent).where(CampusEvent.id == event_id))
    if ev is None:
        raise HTTPException(status_code=404, detail="Campus event not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(ev, field, val)
    db.commit()
    return {"id": str(ev.id), "title": ev.title, "is_active": ev.is_active}


@router.post("/events/{event_id}/register", status_code=status.HTTP_201_CREATED)
def register_for_campus_event(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    ev = db.scalar(select(CampusEvent).where(CampusEvent.id == event_id, CampusEvent.is_active.is_(True)))
    if ev is None:
        raise HTTPException(status_code=404, detail="Active campus event not found.")

    active_count = int(
        db.scalar(
            select(func.count(EventRegistration.id)).where(
                EventRegistration.event_id == event_id,
                EventRegistration.status != "cancelled",
            )
        )
        or 0
    )
    existing = db.scalar(
        select(EventRegistration).where(
            EventRegistration.event_id == event_id,
            EventRegistration.user_id == current_user.id,
        )
    )
    if existing is not None:
        if existing.status == "cancelled":
            if active_count >= ev.capacity:
                raise HTTPException(status_code=409, detail="Event capacity reached.")
            existing.status = "registered"
            db.commit()
        return {"event_id": str(event_id), "status": existing.status}

    if active_count >= ev.capacity:
        raise HTTPException(status_code=409, detail="Event capacity reached.")

    reg = EventRegistration(event_id=event_id, user_id=current_user.id, status="registered")
    db.add(reg)
    db.commit()
    record_learning_activity(
        db,
        user_id=current_user.id,
        points=15,
        reason=f"Registered for campus event: {ev.title}",
        reference_type="campus_event",
        reference_id=str(ev.id),
        idempotency_key=f"event_reg:{ev.id}:{current_user.id}",
    )
    return {"event_id": str(event_id), "status": "registered"}


@router.delete("/events/{event_id}/register")
def cancel_campus_event_registration(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    reg = db.scalar(
        select(EventRegistration).where(
            EventRegistration.event_id == event_id,
            EventRegistration.user_id == current_user.id,
        )
    )
    if reg is None:
        raise HTTPException(status_code=404, detail="Registration not found.")
    reg.status = "cancelled"
    db.commit()
    return {"event_id": str(event_id), "status": "cancelled"}


# --- Clubs & Communities (reuses CommunityGroup + GroupMembership) ---

@router.get("/clubs")
def list_campus_clubs_and_communities(
    group_type: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = select(CommunityGroup).where(CommunityGroup.is_active.is_(True)).order_by(CommunityGroup.name.asc())
    if group_type:
        stmt = stmt.where(CommunityGroup.group_type == group_type)
    groups = db.scalars(stmt).all()

    counts_rows = db.execute(
        select(GroupMembership.group_id, func.count(GroupMembership.id))
        .where(GroupMembership.status == "active")
        .group_by(GroupMembership.group_id)
    ).all()
    counts = {gid: int(cnt) for gid, cnt in counts_rows}

    my_memberships = {
        m.group_id: {"status": m.status, "role": m.member_role}
        for m in db.scalars(select(GroupMembership).where(GroupMembership.user_id == current_user.id)).all()
    }

    return [
        {
            "id": str(g.id),
            "slug": g.slug,
            "name": g.name,
            "group_type": g.group_type,
            "category": g.category,
            "join_policy": g.join_policy,
            "description": g.description,
            "member_count": counts.get(g.id, 0),
            "my_membership": my_memberships.get(g.id),
        }
        for g in groups
    ]


@router.post("/clubs", status_code=status.HTTP_201_CREATED)
def create_campus_club(
    payload: ClubCreateRequest,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if db.scalar(select(CommunityGroup).where(CommunityGroup.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="Club or community slug already exists.")
    grp = CommunityGroup(
        slug=payload.slug.strip().lower(),
        name=payload.name.strip(),
        group_type=payload.group_type,
        category=payload.category.strip(),
        join_policy=payload.join_policy,
        description=payload.description.strip(),
        created_by=actor.id,
        is_active=True,
    )
    db.add(grp)
    db.flush()
    db.add(
        GroupMembership(
            group_id=grp.id,
            user_id=actor.id,
            member_role="lead",
            status="active",
        )
    )
    db.commit()
    db.refresh(grp)
    return {"id": str(grp.id), "slug": grp.slug, "name": grp.name, "join_policy": grp.join_policy}


@router.post("/clubs/{group_id}/join", status_code=status.HTTP_201_CREATED)
def join_club_or_community(
    group_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    grp = db.scalar(select(CommunityGroup).where(CommunityGroup.id == group_id, CommunityGroup.is_active.is_(True)))
    if grp is None:
        raise HTTPException(status_code=404, detail="Community or club not found.")

    existing = db.scalar(
        select(GroupMembership).where(
            GroupMembership.group_id == group_id,
            GroupMembership.user_id == current_user.id,
        )
    )
    if existing is not None:
        return {"membership_id": str(existing.id), "status": existing.status}

    initial_status = "pending" if grp.join_policy == "approval" else "active"
    mem = GroupMembership(
        group_id=group_id,
        user_id=current_user.id,
        member_role="member",
        status=initial_status,
    )
    db.add(mem)
    db.commit()
    db.refresh(mem)
    return {"membership_id": str(mem.id), "status": mem.status}


@router.get("/clubs/{group_id}/requests")
def list_club_membership_requests(
    group_id: UUID,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    grp = db.scalar(select(CommunityGroup).where(CommunityGroup.id == group_id))
    if grp is None:
        raise HTTPException(status_code=404, detail="Club not found.")
    is_admin = actor.role in ADMIN_ROLES or grp.created_by == actor.id
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only club leads or admins can review membership requests.")
    rows = db.execute(
        select(GroupMembership, User)
        .join(User, User.id == GroupMembership.user_id)
        .where(GroupMembership.group_id == group_id, GroupMembership.status == "pending")
    ).all()
    return [
        {
            "membership_id": str(m.id),
            "user_name": u.full_name,
            "status": m.status,
            "requested_at": m.joined_at.isoformat(),
        }
        for m, u in rows
    ]


@router.post("/clubs/{group_id}/members/{membership_id}/review")
def review_club_membership_request(
    group_id: UUID,
    membership_id: UUID,
    payload: MembershipDecisionRequest,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    grp = db.scalar(select(CommunityGroup).where(CommunityGroup.id == group_id))
    if grp is None:
        raise HTTPException(status_code=404, detail="Club not found.")
    if actor.role not in ADMIN_ROLES and grp.created_by != actor.id:
        raise HTTPException(status_code=403, detail="Only club leads or admins can approve requests.")

    mem = db.scalar(
        select(GroupMembership).where(
            GroupMembership.id == membership_id,
            GroupMembership.group_id == group_id,
        )
    )
    if mem is None:
        raise HTTPException(status_code=404, detail="Membership request not found.")
    mem.status = payload.decision
    db.commit()
    return {"membership_id": str(mem.id), "status": mem.status}


# --- Community Announcements ---

@router.get("/announcements")
def list_announcements(
    group_id: UUID | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(CommunityAnnouncement, User, CommunityGroup)
        .join(User, User.id == CommunityAnnouncement.author_id)
        .outerjoin(CommunityGroup, CommunityGroup.id == CommunityAnnouncement.group_id)
        .order_by(CommunityAnnouncement.is_pinned.desc(), CommunityAnnouncement.created_at.desc())
        .limit(40)
    )
    if group_id is not None:
        stmt = stmt.where(CommunityAnnouncement.group_id == group_id)
    rows = db.execute(stmt).all()
    return [
        {
            "id": str(ann.id),
            "group_id": str(ann.group_id) if ann.group_id else None,
            "group_name": grp.name if grp else "Campus Wide",
            "title": ann.title,
            "body": ann.body,
            "is_pinned": ann.is_pinned,
            "author_name": u.full_name,
            "created_at": ann.created_at.isoformat(),
        }
        for ann, u, grp in rows
    ]


@router.post("/announcements", status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: AnnouncementCreateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    ann = CommunityAnnouncement(
        group_id=payload.group_id,
        author_id=actor.id,
        title=payload.title.strip(),
        body=payload.body.strip(),
        is_pinned=payload.is_pinned,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return {"id": str(ann.id), "title": ann.title, "is_pinned": ann.is_pinned}


# --- Team Contribution Tracking ---

@router.get("/teams/{team_id}/contributions")
def list_team_contributions(
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    is_member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == current_user.id)
    )
    if is_member is None:
        raise HTTPException(status_code=403, detail="Only team members can inspect team contribution logs.")
    rows = db.execute(
        select(TeamContribution, User)
        .join(User, User.id == TeamContribution.user_id)
        .where(TeamContribution.team_id == team_id)
        .order_by(TeamContribution.created_at.desc())
    ).all()
    return [
        {
            "id": str(c.id),
            "member_name": u.full_name,
            "summary": c.summary,
            "hours_logged": c.hours_logged,
            "milestone": c.milestone,
            "created_at": c.created_at.isoformat(),
        }
        for c, u in rows
    ]


@router.post("/teams/{team_id}/contributions", status_code=status.HTTP_201_CREATED)
def log_team_contribution(
    team_id: UUID,
    payload: TeamContributionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    is_member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == current_user.id)
    )
    if is_member is None:
        raise HTTPException(status_code=403, detail="Only team members can log contributions.")

    contrib = TeamContribution(
        team_id=team_id,
        user_id=current_user.id,
        summary=payload.summary.strip(),
        hours_logged=payload.hours_logged,
        milestone=payload.milestone.strip() if payload.milestone else None,
    )
    db.add(contrib)
    db.commit()
    db.refresh(contrib)
    return {"id": str(contrib.id), "hours_logged": contrib.hours_logged, "summary": contrib.summary}
