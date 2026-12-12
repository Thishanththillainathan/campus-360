from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.roadmap import ProgressHistory
from app.models.user import User
from app.schemas.roadmap import ProgressSnapshotResponse
from app.services.analysis_service import resolve_user_career

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("", response_model=list[ProgressSnapshotResponse])
def get_progress_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProgressSnapshotResponse]:
    career = resolve_user_career(db, current_user)
    rows = db.scalars(
        select(ProgressHistory)
        .where(
            ProgressHistory.user_id == current_user.id,
            ProgressHistory.career_id == career.id,
        )
        .order_by(ProgressHistory.created_at.asc())
        .limit(100)
    ).all()

    return [
        ProgressSnapshotResponse(
            id=row.id,
            claimed_coverage=row.claimed_coverage,
            evidenced_coverage=row.evidenced_coverage,
            event_type=row.event_type,
            event_summary=row.event_summary,
            diff_json=row.diff_json,
            created_at=row.created_at,
        )
        for row in rows
    ]
