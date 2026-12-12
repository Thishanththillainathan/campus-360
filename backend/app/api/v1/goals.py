from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.advanced_learning import StudentCareerGoal
from app.models.career import CareerPath
from app.models.user import User
from app.schemas.advanced_learning import CareerGoalItem, CareerGoalsUpdateRequest

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[CareerGoalItem])
def list_career_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CareerGoalItem]:
    rows = db.execute(
        select(StudentCareerGoal, CareerPath)
        .join(CareerPath, CareerPath.id == StudentCareerGoal.career_id)
        .where(StudentCareerGoal.user_id == current_user.id)
        .order_by(StudentCareerGoal.priority_rank.asc())
    ).all()

    if rows:
        return [
            CareerGoalItem(
                career_slug=c.slug,
                career_title=c.title,
                priority_rank=g.priority_rank,
                is_primary=g.is_primary,
            )
            for g, c in rows
        ]

    # Backward-compatible fallback to profile target_career_slug
    if current_user.profile and current_user.profile.target_career_slug:
        c = db.scalar(
            select(CareerPath).where(CareerPath.slug == current_user.profile.target_career_slug)
        )
        if c:
            return [
                CareerGoalItem(
                    career_slug=c.slug,
                    career_title=c.title,
                    priority_rank=1,
                    is_primary=True,
                )
            ]
    return []


@router.put("", response_model=list[CareerGoalItem])
def set_career_goals(
    payload: CareerGoalsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CareerGoalItem]:
    unique_slugs = list(dict.fromkeys(s.strip().lower() for s in payload.career_slugs if s.strip()))
    if not unique_slugs or len(unique_slugs) > 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Select between 1 and 3 distinct target careers.",
        )

    careers = db.scalars(
        select(CareerPath).where(CareerPath.slug.in_(unique_slugs), CareerPath.is_active.is_(True))
    ).all()
    by_slug = {c.slug: c for c in careers}
    missing = [s for s in unique_slugs if s not in by_slug]
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"Career path(s) not found: {', '.join(missing)}",
        )

    existing = db.scalars(
        select(StudentCareerGoal).where(StudentCareerGoal.user_id == current_user.id)
    ).all()
    for row in existing:
        db.delete(row)
    db.flush()

    items: list[CareerGoalItem] = []
    for idx, slug in enumerate(unique_slugs, start=1):
        c = by_slug[slug]
        db.add(
            StudentCareerGoal(
                user_id=current_user.id,
                career_id=c.id,
                priority_rank=idx,
                is_primary=(idx == 1),
            )
        )
        items.append(
            CareerGoalItem(
                career_slug=c.slug,
                career_title=c.title,
                priority_rank=idx,
                is_primary=(idx == 1),
            )
        )

    if current_user.profile is not None:
        current_user.profile.target_career_slug = unique_slugs[0]

    db.commit()
    return items
