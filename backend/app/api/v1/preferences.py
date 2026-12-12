from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.governance import UserAccessibilityPref
from app.models.user import User
from app.schemas.governance import (
    AccessibilityPrefResponse,
    AccessibilityPrefUpdateRequest,
)

router = APIRouter(prefix="/preferences", tags=["preferences"])


def _get_or_create_pref(db: Session, user: User) -> UserAccessibilityPref:
    pref = db.scalar(
        select(UserAccessibilityPref).where(UserAccessibilityPref.user_id == user.id)
    )
    if pref is not None:
        return pref
    pref = UserAccessibilityPref(user_id=user.id)
    db.add(pref)
    db.commit()
    db.refresh(pref)
    return pref


@router.get("/accessibility", response_model=AccessibilityPrefResponse)
def get_accessibility_prefs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccessibilityPrefResponse:
    pref = _get_or_create_pref(db, current_user)
    return AccessibilityPrefResponse(
        locale=pref.locale,  # type: ignore[arg-type]
        font_scale=pref.font_scale,
        high_contrast=pref.high_contrast,
        reduced_motion=pref.reduced_motion,
        screen_reader_hints=pref.screen_reader_hints,
    )


@router.put("/accessibility", response_model=AccessibilityPrefResponse)
def update_accessibility_prefs(
    payload: AccessibilityPrefUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccessibilityPrefResponse:
    pref = _get_or_create_pref(db, current_user)
    pref.locale = payload.locale
    pref.font_scale = payload.font_scale
    pref.high_contrast = payload.high_contrast
    pref.reduced_motion = payload.reduced_motion
    pref.screen_reader_hints = payload.screen_reader_hints
    db.commit()
    db.refresh(pref)
    return AccessibilityPrefResponse(
        locale=pref.locale,  # type: ignore[arg-type]
        font_scale=pref.font_scale,
        high_contrast=pref.high_contrast,
        reduced_motion=pref.reduced_motion,
        screen_reader_hints=pref.screen_reader_hints,
    )
