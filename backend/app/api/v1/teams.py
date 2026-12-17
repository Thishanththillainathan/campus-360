from collections import defaultdict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.career import Skill
from app.models.student_projects import StudentProject
from app.models.teams import (
    StudentTeam,
    TeamJoinRequest,
    TeamMember,
    TeamSkill,
    TeamTask,
)
from app.models.user import User
from app.schemas.teams import (
    TeamCreateRequest,
    TeamJoinRequestCreate,
    TeamJoinRequestDecision,
    TeamJoinRequestResponse,
    TeamMemberItem,
    TeamMemberUpdateRequest,
    TeamResponse,
    TeamSkillItem,
    TeamTaskCreateRequest,
    TeamTaskResponse,
    TeamTaskUpdateRequest,
    TeamUpdateRequest,
)
from app.services.achievement_service import record_learning_activity

router = APIRouter(prefix="/teams", tags=["teams"])


def _build_team_responses(
    db: Session, teams: list[StudentTeam], current_user: User, *, include_members: bool = True
) -> list[TeamResponse]:
    if not teams:
        return []
    team_ids = [t.id for t in teams]
    owner_ids = {t.owner_id for t in teams}
    owners = {
        u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(owner_ids))).all()
    }

    skill_rows = db.execute(
        select(TeamSkill.team_id, Skill)
        .join(Skill, Skill.id == TeamSkill.skill_id)
        .where(TeamSkill.team_id.in_(team_ids))
        .order_by(Skill.name)
    ).all()
    skills_by_team: dict[UUID, list[TeamSkillItem]] = defaultdict(list)
    for tid, sk in skill_rows:
        skills_by_team[tid].append(
            TeamSkillItem(skill_id=sk.id, skill_slug=sk.slug, skill_name=sk.name)
        )

    member_rows = db.execute(
        select(TeamMember, User.full_name)
        .join(User, User.id == TeamMember.user_id)
        .where(TeamMember.team_id.in_(team_ids))
        .order_by(TeamMember.joined_at.asc())
    ).all()
    members_by_team: dict[UUID, list[TeamMemberItem]] = defaultdict(list)
    member_user_ids_by_team: dict[UUID, set[UUID]] = defaultdict(set)
    for tm, uname in member_rows:
        member_user_ids_by_team[tm.team_id].add(tm.user_id)
        members_by_team[tm.team_id].append(
            TeamMemberItem(
                id=tm.id,
                user_id=tm.user_id,
                full_name=uname,
                role=tm.role,
                responsibilities=tm.responsibilities,
                joined_at=tm.joined_at,
            )
        )

    my_reqs = db.scalars(
        select(TeamJoinRequest)
        .where(
            TeamJoinRequest.team_id.in_(team_ids),
            TeamJoinRequest.user_id == current_user.id,
        )
        .order_by(TeamJoinRequest.created_at.desc())
    ).all()
    req_status_by_team: dict[UUID, str] = {}
    for r in my_reqs:
        if r.team_id not in req_status_by_team:
            req_status_by_team[r.team_id] = r.status

    results: list[TeamResponse] = []
    for t in teams:
        is_member = current_user.id in member_user_ids_by_team[t.id]
        results.append(
            TeamResponse(
                id=t.id,
                owner_id=t.owner_id,
                owner_name=owners.get(t.owner_id, "Team Owner"),
                name=t.name,
                description=t.description,
                category=t.category,
                project_id=t.project_id,
                max_members=t.max_members,
                visibility=t.visibility,
                member_count=len(members_by_team[t.id]),
                is_member=is_member,
                is_owner=(t.owner_id == current_user.id),
                my_request_status=req_status_by_team.get(t.id),
                required_skills=skills_by_team.get(t.id, []),
                members=members_by_team.get(t.id, []) if include_members else [],
                created_at=t.created_at,
                updated_at=t.updated_at,
            )
        )
    return results


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamResponse:
    if payload.project_id is not None:
        proj = db.scalar(
            select(StudentProject).where(
                StudentProject.id == payload.project_id,
                StudentProject.user_id == current_user.id,
            )
        )
        if proj is None:
            raise HTTPException(status_code=404, detail="Linked project not found.")

    team = StudentTeam(
        owner_id=current_user.id,
        name=payload.name,
        description=payload.description,
        category=payload.category.strip(),
        project_id=payload.project_id,
        max_members=payload.max_members,
        visibility=payload.visibility,
    )
    db.add(team)
    db.flush()

    db.add(
        TeamMember(
            team_id=team.id,
            user_id=current_user.id,
            role="owner",
            responsibilities="Team lead and coordinator",
        )
    )

    if payload.required_skill_slugs:
        clean_slugs = list(
            dict.fromkeys(s.strip().lower() for s in payload.required_skill_slugs if s.strip())
        )
        skills = db.scalars(select(Skill).where(Skill.slug.in_(clean_slugs))).all()
        by_slug = {s.slug: s for s in skills}
        missing = [s for s in clean_slugs if s not in by_slug]
        if missing:
            db.rollback()
            raise HTTPException(
                status_code=404, detail=f"Unknown skill slug(s): {', '.join(missing)}"
            )
        for slug in clean_slugs:
            db.add(TeamSkill(team_id=team.id, skill_id=by_slug[slug].id))

    db.commit()
    db.refresh(team)

    record_learning_activity(
        db,
        user_id=current_user.id,
        points=25,
        reason=f"Created collaboration team: {team.name}",
        reference_type="team",
        reference_id=str(team.id),
        idempotency_key=f"team_create:{team.id}",
    )

    return _build_team_responses(db, [team], current_user)[0]


@router.get("", response_model=list[TeamResponse])
def list_teams(
    category: str | None = Query(default=None),
    skill_slug: str | None = Query(default=None),
    q: str | None = Query(default=None),
    my_teams_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TeamResponse]:
    my_team_ids = set(
        db.scalars(select(TeamMember.team_id).where(TeamMember.user_id == current_user.id)).all()
    )
    stmt = select(StudentTeam).order_by(StudentTeam.created_at.desc())
    if category:
        stmt = stmt.where(StudentTeam.category == category.strip())
    rows = db.scalars(stmt).all()

    filtered: list[StudentTeam] = []
    q_lower = q.strip().lower() if q else None
    for t in rows:
        is_member = t.id in my_team_ids or t.owner_id == current_user.id
        if my_teams_only and not is_member:
            continue
        if t.visibility == "private" and not is_member:
            continue
        if q_lower and q_lower not in t.name.lower() and q_lower not in t.description.lower():
            continue
        filtered.append(t)

    responses = _build_team_responses(db, filtered, current_user)
    if skill_slug:
        target = skill_slug.strip().lower()
        responses = [
            r for r in responses if any(sk.skill_slug == target for sk in r.required_skills)
        ]
    return responses


@router.patch("/join-requests/{request_id}", response_model=TeamJoinRequestResponse)
def respond_join_request(
    request_id: UUID,
    payload: TeamJoinRequestDecision,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamJoinRequestResponse:
    req = db.scalar(select(TeamJoinRequest).where(TeamJoinRequest.id == request_id))
    if req is None:
        raise HTTPException(status_code=404, detail="Join request not found.")
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == req.team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    if team.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the team owner can manage join requests.")
    if req.status != "pending":
        raise HTTPException(status_code=409, detail="This join request has already been processed.")

    if payload.status == "approved":
        current_members = db.scalars(
            select(TeamMember).where(TeamMember.team_id == team.id)
        ).all()
        already_member = any(m.user_id == req.user_id for m in current_members)
        if not already_member and len(current_members) >= team.max_members:
            raise HTTPException(status_code=409, detail="Team has reached maximum member capacity.")
        if not already_member:
            db.add(TeamMember(team_id=team.id, user_id=req.user_id, role="member"))

    req.status = payload.status
    db.commit()
    db.refresh(req)

    if payload.status == "approved":
        record_learning_activity(
            db,
            user_id=req.user_id,
            points=20,
            reason=f"Joined collaboration team: {team.name}",
            reference_type="team_member",
            reference_id=f"{team.id}:{req.user_id}",
            idempotency_key=f"team_join:{team.id}:{req.user_id}",
        )

    requester = db.scalar(select(User).where(User.id == req.user_id))
    return TeamJoinRequestResponse(
        id=req.id,
        team_id=team.id,
        team_name=team.name,
        user_id=req.user_id,
        user_name=requester.full_name if requester else "Student",
        message=req.message,
        status=req.status,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


@router.get("/{team_id}", response_model=TeamResponse)
def get_team_detail(
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamResponse:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    is_member = (
        db.scalar(
            select(TeamMember.id).where(
                TeamMember.team_id == team.id, TeamMember.user_id == current_user.id
            )
        )
        is not None
    )
    if team.visibility == "private" and not is_member and team.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="This team is private.")
    return _build_team_responses(db, [team], current_user)[0]


@router.patch("/{team_id}", response_model=TeamResponse)
def update_team(
    team_id: UUID,
    payload: TeamUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamResponse:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    if team.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the team owner can update team settings.")

    if payload.name is not None:
        team.name = payload.name.strip()
    if payload.description is not None:
        team.description = payload.description.strip()
    if payload.category is not None:
        team.category = payload.category.strip()
    if payload.max_members is not None:
        curr_count = len(
            db.scalars(select(TeamMember.id).where(TeamMember.team_id == team.id)).all()
        )
        if payload.max_members < curr_count:
            raise HTTPException(
                status_code=422, detail="max_members cannot be less than current member count."
            )
        team.max_members = payload.max_members
    if payload.visibility is not None:
        team.visibility = payload.visibility
    if payload.required_skill_slugs is not None:
        clean_slugs = list(
            dict.fromkeys(s.strip().lower() for s in payload.required_skill_slugs if s.strip())
        )
        skills = (
            db.scalars(select(Skill).where(Skill.slug.in_(clean_slugs))).all()
            if clean_slugs
            else []
        )
        by_slug = {s.slug: s for s in skills}
        missing = [s for s in clean_slugs if s not in by_slug]
        if missing:
            raise HTTPException(
                status_code=404, detail=f"Unknown skill slug(s): {', '.join(missing)}"
            )
        for old_ts in db.scalars(select(TeamSkill).where(TeamSkill.team_id == team.id)).all():
            db.delete(old_ts)
        db.flush()
        for slug in clean_slugs:
            db.add(TeamSkill(team_id=team.id, skill_id=by_slug[slug].id))

    db.commit()
    db.refresh(team)
    return _build_team_responses(db, [team], current_user)[0]


@router.post(
    "/{team_id}/join-requests",
    response_model=TeamJoinRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_join_request(
    team_id: UUID,
    payload: TeamJoinRequestCreate | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamJoinRequestResponse:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    if team.visibility == "private":
        raise HTTPException(status_code=403, detail="Cannot request to join a private team.")

    already_member = db.scalar(
        select(TeamMember.id).where(
            TeamMember.team_id == team.id, TeamMember.user_id == current_user.id
        )
    )
    if already_member is not None:
        raise HTTPException(status_code=409, detail="You are already a member of this team.")

    pending_existing = db.scalar(
        select(TeamJoinRequest).where(
            TeamJoinRequest.team_id == team.id,
            TeamJoinRequest.user_id == current_user.id,
            TeamJoinRequest.status == "pending",
        )
    )
    if pending_existing is not None:
        raise HTTPException(status_code=409, detail="You already have a pending join request.")

    member_count = len(db.scalars(select(TeamMember.id).where(TeamMember.team_id == team.id)).all())
    if member_count >= team.max_members:
        raise HTTPException(status_code=409, detail="This team is currently full.")

    req = TeamJoinRequest(
        team_id=team.id,
        user_id=current_user.id,
        message=payload.message.strip() if (payload and payload.message) else None,
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return TeamJoinRequestResponse(
        id=req.id,
        team_id=team.id,
        team_name=team.name,
        user_id=current_user.id,
        user_name=current_user.full_name,
        message=req.message,
        status=req.status,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


@router.get("/{team_id}/join-requests", response_model=list[TeamJoinRequestResponse])
def list_team_join_requests(
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TeamJoinRequestResponse]:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    if team.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the team owner can view join requests.")

    rows = db.execute(
        select(TeamJoinRequest, User.full_name)
        .join(User, User.id == TeamJoinRequest.user_id)
        .where(TeamJoinRequest.team_id == team.id)
        .order_by(TeamJoinRequest.created_at.desc())
    ).all()
    return [
        TeamJoinRequestResponse(
            id=r.id,
            team_id=team.id,
            team_name=team.name,
            user_id=r.user_id,
            user_name=uname,
            message=r.message,
            status=r.status,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r, uname in rows
    ]


@router.get("/{team_id}/members", response_model=list[TeamMemberItem])
def list_team_members(
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TeamMemberItem]:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    is_member = (
        db.scalar(
            select(TeamMember.id).where(
                TeamMember.team_id == team.id, TeamMember.user_id == current_user.id
            )
        )
        is not None
    )
    if team.visibility == "private" and not is_member:
        raise HTTPException(status_code=403, detail="Not authorized to view private team members.")
    return _build_team_responses(db, [team], current_user)[0].members


@router.patch("/{team_id}/members/{member_user_id}", response_model=TeamMemberItem)
def update_team_member(
    team_id: UUID,
    member_user_id: UUID,
    payload: TeamMemberUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamMemberItem:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    if team.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the team owner can assign team roles.")
    tm = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id, TeamMember.user_id == member_user_id
        )
    )
    if tm is None:
        raise HTTPException(status_code=404, detail="Team member not found.")
    if payload.role is not None:
        tm.role = payload.role.strip()
    if "responsibilities" in payload.model_fields_set:
        tm.responsibilities = (
            payload.responsibilities.strip() if payload.responsibilities else None
        )
    db.commit()
    db.refresh(tm)
    user = db.scalar(select(User).where(User.id == tm.user_id))
    return TeamMemberItem(
        id=tm.id,
        user_id=tm.user_id,
        full_name=user.full_name if user else "Member",
        role=tm.role,
        responsibilities=tm.responsibilities,
        joined_at=tm.joined_at,
    )


@router.delete("/{team_id}/members/{member_user_id}")
def remove_team_member(
    team_id: UUID,
    member_user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    team = db.scalar(select(StudentTeam).where(StudentTeam.id == team_id))
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    if member_user_id == team.owner_id:
        raise HTTPException(status_code=422, detail="Team owner cannot be removed from their own team.")
    if current_user.id != team.owner_id and current_user.id != member_user_id:
        raise HTTPException(status_code=403, detail="Only the team owner or the member may remove membership.")

    tm = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team.id, TeamMember.user_id == member_user_id
        )
    )
    if tm is None:
        raise HTTPException(status_code=404, detail="Team member not found.")
    db.delete(tm)
    db.commit()
    return {"message": "Member removed from team"}


@router.get("/{team_id}/tasks", response_model=list[TeamTaskResponse])
def list_team_tasks(
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TeamTaskResponse]:
    is_member = db.scalar(
        select(TeamMember.id).where(
            TeamMember.team_id == team_id, TeamMember.user_id == current_user.id
        )
    )
    if is_member is None:
        raise HTTPException(status_code=403, detail="Only team members can view team workspace tasks.")
    rows = db.execute(
        select(TeamTask, User.full_name)
        .outerjoin(User, User.id == TeamTask.assigned_to)
        .where(TeamTask.team_id == team_id)
        .order_by(TeamTask.created_at.desc())
    ).all()
    return [
        TeamTaskResponse(
            id=t.id,
            team_id=t.team_id,
            assigned_to=t.assigned_to,
            assigned_to_name=uname,
            title=t.title,
            description=t.description,
            status=t.status,
            milestone=t.milestone,
            due_at=t.due_at,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t, uname in rows
    ]


@router.post("/{team_id}/tasks", response_model=TeamTaskResponse, status_code=status.HTTP_201_CREATED)
def create_team_task(
    team_id: UUID,
    payload: TeamTaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamTaskResponse:
    is_member = db.scalar(
        select(TeamMember.id).where(
            TeamMember.team_id == team_id, TeamMember.user_id == current_user.id
        )
    )
    if is_member is None:
        raise HTTPException(status_code=403, detail="Only team members can create team tasks.")

    if payload.assigned_to is not None:
        assignee_member = db.scalar(
            select(TeamMember.id).where(
                TeamMember.team_id == team_id, TeamMember.user_id == payload.assigned_to
            )
        )
        if assignee_member is None:
            raise HTTPException(status_code=422, detail="Assignee must be a member of this team.")

    task = TeamTask(
        team_id=team_id,
        assigned_to=payload.assigned_to,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        status="todo",
        milestone=payload.milestone.strip() if payload.milestone else None,
        due_at=payload.due_at,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    assignee = (
        db.scalar(select(User.full_name).where(User.id == task.assigned_to))
        if task.assigned_to
        else None
    )
    return TeamTaskResponse(
        id=task.id,
        team_id=task.team_id,
        assigned_to=task.assigned_to,
        assigned_to_name=assignee,
        title=task.title,
        description=task.description,
        status=task.status,
        milestone=task.milestone,
        due_at=task.due_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.patch("/{team_id}/tasks/{task_id}", response_model=TeamTaskResponse)
def update_team_task(
    team_id: UUID,
    task_id: UUID,
    payload: TeamTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamTaskResponse:
    is_member = db.scalar(
        select(TeamMember.id).where(
            TeamMember.team_id == team_id, TeamMember.user_id == current_user.id
        )
    )
    if is_member is None:
        raise HTTPException(status_code=403, detail="Only team members can update team tasks.")
    task = db.scalar(
        select(TeamTask).where(TeamTask.id == task_id, TeamTask.team_id == team_id)
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Team task not found.")

    if payload.status is not None:
        task.status = payload.status
    if "assigned_to" in payload.model_fields_set:
        if payload.assigned_to is not None:
            assignee_member = db.scalar(
                select(TeamMember.id).where(
                    TeamMember.team_id == team_id, TeamMember.user_id == payload.assigned_to
                )
            )
            if assignee_member is None:
                raise HTTPException(status_code=422, detail="Assignee must be a member of this team.")
        task.assigned_to = payload.assigned_to
    if "milestone" in payload.model_fields_set:
        task.milestone = payload.milestone.strip() if payload.milestone else None

    db.commit()
    db.refresh(task)
    assignee = (
        db.scalar(select(User.full_name).where(User.id == task.assigned_to))
        if task.assigned_to
        else None
    )
    return TeamTaskResponse(
        id=task.id,
        team_id=task.team_id,
        assigned_to=task.assigned_to,
        assigned_to_name=assignee,
        title=task.title,
        description=task.description,
        status=task.status,
        milestone=task.milestone,
        due_at=task.due_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )
