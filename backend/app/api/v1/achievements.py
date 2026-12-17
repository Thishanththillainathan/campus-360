from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.achievements import (
    AchievementDefinition,
    PointTransaction,
    UserAchievement,
    UserPoints,
    UserStreak,
)
from app.models.user import StudentProfile, User
from app.schemas.achievements import (
    AchievementDefinitionItem,
    LeaderboardEntry,
    LeaderboardPrivacyUpdateRequest,
    LeaderboardResponse,
    MyAchievementsResponse,
    PointTransactionItem,
    StreakResponse,
)
from app.services.achievement_service import evaluate_achievements

router = APIRouter(tags=["achievements"])


@router.get("/achievements", response_model=list[AchievementDefinitionItem])
def list_all_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AchievementDefinitionItem]:
    evaluate_achievements(db, user_id=current_user.id)
    db.commit()

    defns = db.scalars(
        select(AchievementDefinition).order_by(AchievementDefinition.category, AchievementDefinition.points)
    ).all()
    earned_map = {
        ua.achievement_id: ua.earned_at
        for ua in db.scalars(
            select(UserAchievement).where(UserAchievement.user_id == current_user.id)
        ).all()
    }
    return [
        AchievementDefinitionItem(
            id=d.id,
            slug=d.slug,
            name=d.name,
            description=d.description,
            category=d.category,
            criteria_type=d.criteria_type,
            criteria_threshold=d.criteria_threshold,
            points=d.points,
            badge_icon=d.badge_icon,
            earned=(d.id in earned_map),
            earned_at=earned_map.get(d.id),
        )
        for d in defns
    ]


@router.get("/achievements/me", response_model=MyAchievementsResponse)
def get_my_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MyAchievementsResponse:
    evaluate_achievements(db, user_id=current_user.id)
    db.commit()

    defns = db.scalars(
        select(AchievementDefinition).order_by(AchievementDefinition.category, AchievementDefinition.points)
    ).all()
    earned_map = {
        ua.achievement_id: ua.earned_at
        for ua in db.scalars(
            select(UserAchievement).where(UserAchievement.user_id == current_user.id)
        ).all()
    }
    earned_list: list[AchievementDefinitionItem] = []
    avail_list: list[AchievementDefinitionItem] = []
    for d in defns:
        item = AchievementDefinitionItem(
            id=d.id,
            slug=d.slug,
            name=d.name,
            description=d.description,
            category=d.category,
            criteria_type=d.criteria_type,
            criteria_threshold=d.criteria_threshold,
            points=d.points,
            badge_icon=d.badge_icon,
            earned=(d.id in earned_map),
            earned_at=earned_map.get(d.id),
        )
        if item.earned:
            earned_list.append(item)
        else:
            avail_list.append(item)

    pts_row = db.scalar(select(UserPoints).where(UserPoints.user_id == current_user.id))
    streak_row = db.scalar(select(UserStreak).where(UserStreak.user_id == current_user.id))
    tx_rows = db.scalars(
        select(PointTransaction)
        .where(PointTransaction.user_id == current_user.id)
        .order_by(PointTransaction.created_at.desc())
        .limit(30)
    ).all()

    opt_in = current_user.profile.leaderboard_opt_in if current_user.profile else True
    return MyAchievementsResponse(
        total_points=int(pts_row.total_points) if pts_row else 0,
        leaderboard_opt_in=opt_in,
        current_streak=int(streak_row.current_streak) if streak_row else 0,
        longest_streak=int(streak_row.longest_streak) if streak_row else 0,
        last_activity_date=streak_row.last_activity_date if streak_row else None,
        earned_achievements=earned_list,
        available_achievements=avail_list,
        point_history=[
            PointTransactionItem(
                id=tx.id,
                points=tx.points,
                reason=tx.reason,
                reference_type=tx.reference_type,
                reference_id=tx.reference_id,
                created_at=tx.created_at,
            )
            for tx in tx_rows
        ],
    )


@router.patch("/achievements/me/privacy")
def update_leaderboard_privacy(
    payload: LeaderboardPrivacyUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.profile is None:
        prof = StudentProfile(
            user_id=current_user.id,
            weekly_hours=10,
            onboarding_completed=False,
            leaderboard_opt_in=payload.leaderboard_opt_in,
        )
        db.add(prof)
    else:
        current_user.profile.leaderboard_opt_in = payload.leaderboard_opt_in
    db.commit()
    return {"leaderboard_opt_in": payload.leaderboard_opt_in}


@router.get("/streaks/me", response_model=StreakResponse)
def get_my_streak(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreakResponse:
    streak_row = db.scalar(select(UserStreak).where(UserStreak.user_id == current_user.id))
    since = datetime.now(timezone.utc) - timedelta(days=30)
    tx_dates = db.scalars(
        select(PointTransaction.created_at).where(
            PointTransaction.user_id == current_user.id,
            PointTransaction.created_at >= since,
        )
    ).all()
    unique_dates = sorted({dt.date() for dt in tx_dates}, reverse=True)
    return StreakResponse(
        current_streak=int(streak_row.current_streak) if streak_row else 0,
        longest_streak=int(streak_row.longest_streak) if streak_row else 0,
        last_activity_date=streak_row.last_activity_date if streak_row else None,
        recent_active_dates=unique_dates,
    )


def _build_leaderboard(
    db: Session,
    *,
    current_user: User,
    scope: str,
    limit: int,
    weekly_only: bool = False,
    campus_only: bool = False,
) -> LeaderboardResponse:
    # Filter to active users who opted into the leaderboard
    user_stmt = (
        select(User, StudentProfile)
        .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        .where(User.is_active.is_(True))
    )
    if campus_only:
        if current_user.institution_id is not None:
            user_stmt = user_stmt.where(User.institution_id == current_user.institution_id)
        elif current_user.profile and current_user.profile.college:
            user_stmt = user_stmt.where(
                func.lower(StudentProfile.college) == current_user.profile.college.strip().lower()
            )
        else:
            user_stmt = user_stmt.where(User.id == current_user.id)

    users_rows = db.execute(user_stmt).all()
    opted_in_users: list[tuple[User, StudentProfile | None]] = [
        (u, p) for u, p in users_rows if (p is None or p.leaderboard_opt_in)
    ]
    user_ids = [u.id for u, _ in opted_in_users]

    if not user_ids:
        return LeaderboardResponse(
            scope=scope,
            entries=[],
            my_rank=None,
            my_points=0,
            leaderboard_opt_in=(
                current_user.profile.leaderboard_opt_in if current_user.profile else True
            ),
        )

    if weekly_only:
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        pts_rows = db.execute(
            select(PointTransaction.user_id, func.coalesce(func.sum(PointTransaction.points), 0))
            .where(
                PointTransaction.user_id.in_(user_ids),
                PointTransaction.created_at >= week_ago,
            )
            .group_by(PointTransaction.user_id)
        ).all()
        points_map = {uid: int(total) for uid, total in pts_rows}
    else:
        pts_rows = db.execute(
            select(UserPoints.user_id, UserPoints.total_points).where(
                UserPoints.user_id.in_(user_ids)
            )
        ).all()
        points_map = {uid: int(total) for uid, total in pts_rows}

    badges_rows = db.execute(
        select(UserAchievement.user_id, func.count(UserAchievement.id))
        .where(UserAchievement.user_id.in_(user_ids))
        .group_by(UserAchievement.user_id)
    ).all()
    badges_map = {uid: int(cnt) for uid, cnt in badges_rows}

    streak_rows = db.execute(
        select(UserStreak.user_id, UserStreak.current_streak).where(
            UserStreak.user_id.in_(user_ids)
        )
    ).all()
    streak_map = {uid: int(st) for uid, st in streak_rows}

    scored = [
        (
            u,
            p,
            points_map.get(u.id, 0),
            badges_map.get(u.id, 0),
            streak_map.get(u.id, 0),
        )
        for u, p in opted_in_users
    ]
    scored.sort(key=lambda item: (-item[2], -item[3], -item[4], item[0].full_name.lower()))

    my_rank: int | None = None
    entries: list[LeaderboardEntry] = []
    for idx, (u, p, pts, bdg, stk) in enumerate(scored, start=1):
        if u.id == current_user.id:
            my_rank = idx
        if idx <= limit:
            entries.append(
                LeaderboardEntry(
                    rank=idx,
                    user_id=u.id,
                    full_name=u.full_name,
                    college=p.college if p else None,
                    total_points=pts,
                    badges_count=bdg,
                    current_streak=stk,
                    is_current_user=(u.id == current_user.id),
                )
            )

    my_pts_row = db.scalar(select(UserPoints).where(UserPoints.user_id == current_user.id))
    my_total = (
        points_map.get(current_user.id, 0)
        if weekly_only
        else (int(my_pts_row.total_points) if my_pts_row else 0)
    )
    opt_in = current_user.profile.leaderboard_opt_in if current_user.profile else True
    return LeaderboardResponse(
        scope=scope,
        entries=entries,
        my_rank=my_rank,
        my_points=my_total,
        leaderboard_opt_in=opt_in,
    )


@router.get("/leaderboard", response_model=LeaderboardResponse)
def get_overall_leaderboard(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    return _build_leaderboard(db, current_user=current_user, scope="overall", limit=limit)


@router.get("/leaderboard/weekly", response_model=LeaderboardResponse)
def get_weekly_leaderboard(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    return _build_leaderboard(
        db, current_user=current_user, scope="weekly", limit=limit, weekly_only=True
    )


@router.get("/leaderboard/campus", response_model=LeaderboardResponse)
def get_campus_leaderboard(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    return _build_leaderboard(
        db, current_user=current_user, scope="campus", limit=limit, campus_only=True
    )
