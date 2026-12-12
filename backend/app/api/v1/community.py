from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.ecosystem import (
    AuditLog,
    CommunityGroup,
    DiscussionPost,
    GroupMembership,
    ModerationReport,
    PeerReview,
)
from app.models.user import User
from app.schemas.ecosystem import (
    CommunityGroupResponse,
    DiscussionPostCreate,
    DiscussionPostResponse,
    ModerationReportCreate,
    ModerationResolveRequest,
    PeerReviewCreate,
    PeerReviewResponse,
)

router = APIRouter(prefix="/community", tags=["community"])

MODERATOR_ROLES = ("faculty", "dept_admin", "institution_admin", "admin", "super_admin")


@router.get("/groups", response_model=list[CommunityGroupResponse])
def list_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CommunityGroupResponse]:
    groups = db.scalars(
        select(CommunityGroup).where(CommunityGroup.is_active.is_(True)).order_by(CommunityGroup.name)
    ).all()
    counts = dict(
        db.execute(
            select(GroupMembership.group_id, func.count(GroupMembership.id)).group_by(
                GroupMembership.group_id
            )
        ).all()
    )
    my_groups = set(
        db.scalars(
            select(GroupMembership.group_id).where(GroupMembership.user_id == current_user.id)
        ).all()
    )
    return [
        CommunityGroupResponse(
            id=g.id,
            slug=g.slug,
            name=g.name,
            group_type=g.group_type,
            domain_slug=g.domain_slug,
            description=g.description,
            member_count=int(counts.get(g.id, 0)),
            is_member=(g.id in my_groups),
        )
        for g in groups
    ]


@router.post("/groups/{group_id}/join")
def join_group(
    group_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if db.scalar(select(CommunityGroup).where(CommunityGroup.id == group_id)) is None:
        raise HTTPException(status_code=404, detail="Community group not found.")
    existing = db.scalar(
        select(GroupMembership).where(
            GroupMembership.group_id == group_id,
            GroupMembership.user_id == current_user.id,
        )
    )
    if existing is None:
        db.add(GroupMembership(group_id=group_id, user_id=current_user.id))
        db.commit()
    return {"joined": True}


@router.get("/groups/{group_id}/posts", response_model=list[DiscussionPostResponse])
def list_group_posts(
    group_id: UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DiscussionPostResponse]:
    # Never expose private email, grades, or planner data in public discussions
    rows = db.execute(
        select(DiscussionPost, User.full_name)
        .join(User, User.id == DiscussionPost.author_id)
        .where(DiscussionPost.group_id == group_id, DiscussionPost.is_hidden.is_(False))
        .order_by(DiscussionPost.created_at.desc())
    ).all()
    return [
        DiscussionPostResponse(
            id=post.id,
            group_id=post.group_id,
            author_name=author_name,
            title=post.title,
            body=post.body,
            created_at=post.created_at,
        )
        for post, author_name in rows
    ]


@router.post("/groups/{group_id}/posts", response_model=DiscussionPostResponse, status_code=201)
def create_group_post(
    group_id: UUID,
    payload: DiscussionPostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DiscussionPostResponse:
    if db.scalar(select(CommunityGroup).where(CommunityGroup.id == group_id)) is None:
        raise HTTPException(status_code=404, detail="Community group not found.")
    post = DiscussionPost(
        group_id=group_id,
        author_id=current_user.id,
        title=payload.title.strip(),
        body=payload.body.strip(),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return DiscussionPostResponse(
        id=post.id,
        group_id=post.group_id,
        author_name=current_user.full_name,
        title=post.title,
        body=post.body,
        created_at=post.created_at,
    )


@router.post("/groups/{group_id}/peer-reviews", response_model=PeerReviewResponse, status_code=201)
def create_peer_review(
    group_id: UUID,
    payload: PeerReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PeerReviewResponse:
    review = PeerReview(
        group_id=group_id,
        author_id=current_user.id,
        target_submission_id=payload.target_submission_id,
        feedback_text=payload.feedback_text.strip(),
        rubric_score=payload.rubric_score,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return PeerReviewResponse(
        id=review.id,
        group_id=review.group_id,
        author_name=current_user.full_name,
        target_submission_id=review.target_submission_id,
        feedback_text=review.feedback_text,
        rubric_score=review.rubric_score,
        created_at=review.created_at,
    )


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def report_content(
    payload: ModerationReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    report = ModerationReport(
        reporter_id=current_user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        reason=payload.reason.strip(),
        status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"id": str(report.id), "status": report.status}


@router.post("/moderation/{report_id}/resolve")
def resolve_moderation_report(
    report_id: UUID,
    payload: ModerationResolveRequest,
    moderator: User = Depends(require_roles(*MODERATOR_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    report = db.scalar(select(ModerationReport).where(ModerationReport.id == report_id))
    if report is None:
        raise HTTPException(status_code=404, detail="Moderation report not found.")
    report.status = payload.action
    report.reviewed_by = moderator.id
    if payload.action == "resolved_hidden" and report.target_type == "post":
        post = db.scalar(select(DiscussionPost).where(DiscussionPost.id == report.target_id))
        if post is not None:
            post.is_hidden = True

    db.add(
        AuditLog(
            actor_user_id=moderator.id,
            action=f"moderation_{payload.action}",
            resource_type=report.target_type,
            resource_id=str(report.target_id),
        )
    )
    db.commit()
    return {"id": str(report.id), "status": report.status}
