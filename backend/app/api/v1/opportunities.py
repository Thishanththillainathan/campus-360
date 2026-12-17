from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_optional_current_user, require_roles
from app.db.session import get_db
from app.models.opportunities import Opportunity, OpportunityApplication, OpportunityBookmark
from app.models.user import User
from app.schemas.opportunities import (
    OpportunityApplicationResponse,
    OpportunityApplicationUpdateRequest,
    OpportunityApplyRequest,
    OpportunityCreateRequest,
    OpportunityResponse,
    OpportunityUpdateRequest,
)
from app.services.achievement_service import record_learning_activity

router = APIRouter(prefix="/opportunities", tags=["opportunities"])

OPPORTUNITY_ADMIN_ROLES = ("faculty", "dept_admin", "institution_admin", "admin", "super_admin")


def _to_opportunity_response(
    opp: Opportunity,
    *,
    bookmarked_ids: set[UUID],
    apps_by_opp: dict[UUID, OpportunityApplication],
) -> OpportunityResponse:
    today = date.today()
    is_expired = bool(opp.deadline is not None and opp.deadline < today) or opp.status == "expired"
    app_row = apps_by_opp.get(opp.id)
    return OpportunityResponse(
        id=opp.id,
        title=opp.title,
        type=opp.type,
        organizer=opp.organizer,
        description=opp.description,
        eligibility=opp.eligibility,
        location=opp.location,
        application_url=opp.application_url,
        deadline=opp.deadline,
        status=opp.status,
        is_expired=is_expired,
        is_bookmarked=(opp.id in bookmarked_ids),
        my_application_id=app_row.id if app_row else None,
        my_application_status=app_row.status if app_row else None,
        created_at=opp.created_at,
        updated_at=opp.updated_at,
    )


def _user_opp_context(
    db: Session, user: User | None
) -> tuple[set[UUID], dict[UUID, OpportunityApplication]]:
    if user is None:
        return set(), {}
    bookmarked = set(
        db.scalars(
            select(OpportunityBookmark.opportunity_id).where(OpportunityBookmark.user_id == user.id)
        ).all()
    )
    apps = {
        a.opportunity_id: a
        for a in db.scalars(
            select(OpportunityApplication).where(OpportunityApplication.user_id == user.id)
        ).all()
    }
    return bookmarked, apps


@router.get("", response_model=list[OpportunityResponse])
def list_opportunities(
    q: str | None = Query(default=None),
    type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    deadline_before: date | None = Query(default=None),
    deadline_after: date | None = Query(default=None),
    include_expired: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> list[OpportunityResponse]:
    stmt = select(Opportunity)
    if type:
        stmt = stmt.where(Opportunity.type == type.strip())
    if status_filter:
        stmt = stmt.where(Opportunity.status == status_filter.strip())
    else:
        stmt = stmt.where(Opportunity.status != "archived")

    if deadline_before:
        stmt = stmt.where(Opportunity.deadline <= deadline_before)
    if deadline_after:
        stmt = stmt.where(Opportunity.deadline >= deadline_after)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Opportunity.title.ilike(pattern),
                Opportunity.organizer.ilike(pattern),
                Opportunity.description.ilike(pattern),
            )
        )

    stmt = (
        stmt.order_by(Opportunity.deadline.asc().nulls_last(), Opportunity.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = db.scalars(stmt).all()
    bookmarked, apps = _user_opp_context(db, current_user)
    items = [
        _to_opportunity_response(opp, bookmarked_ids=bookmarked, apps_by_opp=apps) for opp in rows
    ]
    if not include_expired:
        items = [i for i in items if not i.is_expired]
    return items


@router.get("/bookmarks", response_model=list[OpportunityResponse])
def list_bookmarked_opportunities(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OpportunityResponse]:
    rows = db.scalars(
        select(Opportunity)
        .join(OpportunityBookmark, OpportunityBookmark.opportunity_id == Opportunity.id)
        .where(OpportunityBookmark.user_id == current_user.id)
        .order_by(Opportunity.deadline.asc().nulls_last())
    ).all()
    bookmarked, apps = _user_opp_context(db, current_user)
    return [
        _to_opportunity_response(opp, bookmarked_ids=bookmarked, apps_by_opp=apps) for opp in rows
    ]


@router.get("/my-applications", response_model=list[OpportunityApplicationResponse])
def list_my_opportunity_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OpportunityApplicationResponse]:
    rows = db.execute(
        select(OpportunityApplication, Opportunity)
        .join(Opportunity, Opportunity.id == OpportunityApplication.opportunity_id)
        .where(OpportunityApplication.user_id == current_user.id)
        .order_by(OpportunityApplication.updated_at.desc())
    ).all()
    return [
        OpportunityApplicationResponse(
            id=app_row.id,
            opportunity_id=opp.id,
            opportunity_title=opp.title,
            opportunity_type=opp.type,
            organizer=opp.organizer,
            deadline=opp.deadline,
            application_url=opp.application_url,
            status=app_row.status,
            applied_at=app_row.applied_at,
            notes=app_row.notes,
            created_at=app_row.created_at,
            updated_at=app_row.updated_at,
        )
        for app_row, opp in rows
    ]


@router.patch("/applications/{application_id}", response_model=OpportunityApplicationResponse)
def update_opportunity_application(
    application_id: UUID,
    payload: OpportunityApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpportunityApplicationResponse:
    app_row = db.scalar(
        select(OpportunityApplication).where(
            OpportunityApplication.id == application_id,
            OpportunityApplication.user_id == current_user.id,
        )
    )
    if app_row is None:
        raise HTTPException(status_code=404, detail="Opportunity application not found.")
    opp = db.scalar(select(Opportunity).where(Opportunity.id == app_row.opportunity_id))
    assert opp is not None

    if payload.status is not None:
        app_row.status = payload.status
        if payload.status == "APPLIED" and app_row.applied_at is None:
            app_row.applied_at = datetime.now(timezone.utc)
    if "notes" in payload.model_fields_set:
        app_row.notes = payload.notes.strip() if payload.notes else None

    db.commit()
    db.refresh(app_row)
    return OpportunityApplicationResponse(
        id=app_row.id,
        opportunity_id=opp.id,
        opportunity_title=opp.title,
        opportunity_type=opp.type,
        organizer=opp.organizer,
        deadline=opp.deadline,
        application_url=opp.application_url,
        status=app_row.status,
        applied_at=app_row.applied_at,
        notes=app_row.notes,
        created_at=app_row.created_at,
        updated_at=app_row.updated_at,
    )


@router.get("/{opportunity_id}", response_model=OpportunityResponse)
def get_opportunity(
    opportunity_id: UUID,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> OpportunityResponse:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    bookmarked, apps = _user_opp_context(db, current_user)
    return _to_opportunity_response(opp, bookmarked_ids=bookmarked, apps_by_opp=apps)


@router.post("", response_model=OpportunityResponse, status_code=status.HTTP_201_CREATED)
def create_opportunity(
    payload: OpportunityCreateRequest,
    admin: User = Depends(require_roles(*OPPORTUNITY_ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> OpportunityResponse:
    opp = Opportunity(
        title=payload.title,
        type=payload.type,
        organizer=payload.organizer,
        description=payload.description,
        eligibility=payload.eligibility.strip(),
        location=payload.location.strip(),
        application_url=str(payload.application_url),
        deadline=payload.deadline,
        status=payload.status,
        created_by=admin.id,
    )
    db.add(opp)
    db.commit()
    db.refresh(opp)
    return _to_opportunity_response(opp, bookmarked_ids=set(), apps_by_opp={})


@router.patch("/{opportunity_id}", response_model=OpportunityResponse)
def update_opportunity(
    opportunity_id: UUID,
    payload: OpportunityUpdateRequest,
    _admin: User = Depends(require_roles(*OPPORTUNITY_ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> OpportunityResponse:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    if payload.title is not None:
        opp.title = payload.title.strip()
    if payload.type is not None:
        opp.type = payload.type
    if payload.organizer is not None:
        opp.organizer = payload.organizer.strip()
    if payload.description is not None:
        opp.description = payload.description.strip()
    if payload.eligibility is not None:
        opp.eligibility = payload.eligibility.strip()
    if payload.location is not None:
        opp.location = payload.location.strip()
    if payload.application_url is not None:
        opp.application_url = str(payload.application_url)
    if "deadline" in payload.model_fields_set:
        opp.deadline = payload.deadline
    if payload.status is not None:
        opp.status = payload.status

    db.commit()
    db.refresh(opp)
    return _to_opportunity_response(opp, bookmarked_ids=set(), apps_by_opp={})


@router.delete("/{opportunity_id}")
def archive_opportunity(
    opportunity_id: UUID,
    _admin: User = Depends(require_roles(*OPPORTUNITY_ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    opp.status = "archived"
    db.commit()
    return {"message": "Opportunity archived"}


@router.post("/{opportunity_id}/bookmark", status_code=status.HTTP_201_CREATED)
def bookmark_opportunity(
    opportunity_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    existing = db.scalar(
        select(OpportunityBookmark).where(
            OpportunityBookmark.user_id == current_user.id,
            OpportunityBookmark.opportunity_id == opp.id,
        )
    )
    if existing is None:
        db.add(OpportunityBookmark(user_id=current_user.id, opportunity_id=opp.id))
        db.commit()
    return {"bookmarked": True, "opportunity_id": str(opp.id)}


@router.delete("/{opportunity_id}/bookmark")
def unbookmark_opportunity(
    opportunity_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    bm = db.scalar(
        select(OpportunityBookmark).where(
            OpportunityBookmark.user_id == current_user.id,
            OpportunityBookmark.opportunity_id == opportunity_id,
        )
    )
    if bm is not None:
        db.delete(bm)
        db.commit()
    return {"bookmarked": False, "opportunity_id": str(opportunity_id)}


@router.post(
    "/{opportunity_id}/apply",
    response_model=OpportunityApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def track_opportunity_application(
    opportunity_id: UUID,
    payload: OpportunityApplyRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpportunityApplicationResponse:
    opp = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id))
    if opp is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")

    req = payload or OpportunityApplyRequest()
    app_row = db.scalar(
        select(OpportunityApplication).where(
            OpportunityApplication.user_id == current_user.id,
            OpportunityApplication.opportunity_id == opp.id,
        )
    )
    now = datetime.now(timezone.utc)
    if app_row is None:
        app_row = OpportunityApplication(
            user_id=current_user.id,
            opportunity_id=opp.id,
            status=req.status,
            applied_at=now if req.status != "SAVED" else None,
            notes=req.notes.strip() if req.notes else None,
        )
        db.add(app_row)
    else:
        app_row.status = req.status
        if req.status != "SAVED" and app_row.applied_at is None:
            app_row.applied_at = now
        if req.notes is not None:
            app_row.notes = req.notes.strip() or None

    db.commit()
    db.refresh(app_row)

    if req.status == "APPLIED":
        record_learning_activity(
            db,
            user_id=current_user.id,
            points=15,
            reason=f"Applied to opportunity: {opp.title}",
            reference_type="opportunity_application",
            reference_id=str(app_row.id),
            idempotency_key=f"opp_apply:{app_row.id}",
        )

    return OpportunityApplicationResponse(
        id=app_row.id,
        opportunity_id=opp.id,
        opportunity_title=opp.title,
        opportunity_type=opp.type,
        organizer=opp.organizer,
        deadline=opp.deadline,
        application_url=opp.application_url,
        status=app_row.status,
        applied_at=app_row.applied_at,
        notes=app_row.notes,
        created_at=app_row.created_at,
        updated_at=app_row.updated_at,
    )
