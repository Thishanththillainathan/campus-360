"""API routes for Module 10: Verified Digital Credentials & Public QR Verification."""

from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.credentials import CredentialRecord, CredentialVerificationLog
from app.models.passport import SkillPassport
from app.models.user import User
from app.services.career_intelligence_service import recalculate_readiness_on_event
from app.services.credential_service import (
    build_public_verification_payload,
    issue_or_get_credential,
    transition_credential_status,
)
from app.utils.qr_svg import generate_qr_svg

router = APIRouter(prefix="/credentials", tags=["credentials"])

REVIEWER_ROLES = (
    "admin",
    "super_admin",
    "institution_admin",
    "campus_admin",
    "dept_admin",
    "faculty",
    "reviewer",
)


class CredentialReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(verified|rejected|revoked)$")
    remarks: str = Field(default="", max_length=500)
    expires_at: date | None = None


@router.get("/verify/{credential_code}")
def verify_credential_public(
    credential_code: str,
    db: Session = Depends(get_db),
) -> dict:
    """Public credential verification endpoint for QR scans (zero PII exposed)."""
    return build_public_verification_payload(db, credential_code)


@router.get("/verify/{credential_code}/qr.svg")
def get_credential_qr_svg(
    credential_code: str,
    db: Session = Depends(get_db),
) -> Response:
    rec = db.scalar(
        select(CredentialRecord).where(CredentialRecord.credential_code == credential_code.strip())
    )
    if rec is None:
        raise HTTPException(status_code=404, detail="Credential code not found.")
    verify_url = f"/verify/{rec.credential_code}"
    svg = generate_qr_svg(verify_url, size_px=180)
    return Response(content=svg, media_type="image/svg+xml")


@router.get("/me")
def list_my_credentials(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(CredentialRecord)
        .where(CredentialRecord.user_id == current_user.id)
        .order_by(CredentialRecord.created_at.desc())
    ).all()
    return [
        {
            "id": str(r.id),
            "credential_code": r.credential_code,
            "credential_type": r.credential_type,
            "reference_id": str(r.reference_id),
            "title": r.title,
            "issuer_name": r.issuer_name,
            "description": r.description,
            "status": r.status,
            "issued_at": r.issued_at.isoformat(),
            "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            "review_remarks": r.review_remarks,
            "revoked_reason": r.revoked_reason,
            "qr_svg_url": f"/api/v1/credentials/verify/{r.credential_code}/qr.svg",
            "verify_path": f"/verify/{r.credential_code}",
        }
        for r in rows
    ]


@router.post("/passport-badge", status_code=status.HTTP_201_CREATED)
def generate_passport_verification_badge(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    passport = db.scalar(
        select(SkillPassport).where(SkillPassport.user_id == current_user.id)
    )
    if passport is None:
        raise HTTPException(
            status_code=404,
            detail="Create or open your Digital Skill Passport first before generating a verification badge.",
        )

    rec = issue_or_get_credential(
        db,
        user_id=current_user.id,
        credential_type="passport",
        reference_id=passport.id,
        title=f"CAMPUS 360 Skill Passport — {current_user.full_name}",
        issuer_name="CAMPUS 360 Verified Portfolio Ledger",
        description=f"Verified portfolio anchor for @{passport.slug}",
        initial_status="verified",
        actor_user_id=current_user.id,
    )
    db.commit()
    db.refresh(rec)
    return {
        "id": str(rec.id),
        "credential_code": rec.credential_code,
        "status": rec.status,
        "qr_svg_url": f"/api/v1/credentials/verify/{rec.credential_code}/qr.svg",
        "verify_path": f"/verify/{rec.credential_code}",
    }


@router.get("/pending")
def list_pending_credentials(
    actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(CredentialRecord, User)
        .join(User, User.id == CredentialRecord.user_id)
        .where(CredentialRecord.status == "pending")
        .order_by(CredentialRecord.created_at.asc())
    ).all()
    if actor.role != "super_admin" and actor.institution_id:
        rows = [r for r in rows if r[1].institution_id == actor.institution_id or r[1].institution_id is None]

    return [
        {
            "id": str(c.id),
            "credential_code": c.credential_code,
            "credential_type": c.credential_type,
            "title": c.title,
            "issuer_name": c.issuer_name,
            "holder_name": u.full_name,
            "holder_email": u.email,
            "issued_at": c.issued_at.isoformat(),
            "status": c.status,
        }
        for c, u in rows
    ]


@router.post("/{credential_id}/review")
def review_credential(
    credential_id: UUID,
    payload: CredentialReviewRequest,
    actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    rec = db.scalar(select(CredentialRecord).where(CredentialRecord.id == credential_id))
    if rec is None:
        raise HTTPException(status_code=404, detail="Credential record not found.")

    exp_dt = (
        datetime(payload.expires_at.year, payload.expires_at.month, payload.expires_at.day, tzinfo=timezone.utc)
        if payload.expires_at
        else None
    )
    transition_credential_status(
        db,
        credential=rec,
        new_status=payload.status,
        actor=actor,
        remarks=payload.remarks,
        expires_at=exp_dt,
    )
    db.commit()
    db.refresh(rec)

    holder = db.scalar(select(User).where(User.id == rec.user_id))
    if holder:
        recalculate_readiness_on_event(db, holder, trigger_source=f"credential_{payload.status}")

    logs = db.scalars(
        select(CredentialVerificationLog)
        .where(CredentialVerificationLog.credential_id == rec.id)
        .order_by(CredentialVerificationLog.created_at.desc())
        .limit(10)
    ).all()
    return {
        "id": str(rec.id),
        "credential_code": rec.credential_code,
        "status": rec.status,
        "review_remarks": rec.review_remarks,
        "revoked_reason": rec.revoked_reason,
        "audit_logs": [
            {
                "action": l.action,
                "status_before": l.status_before,
                "status_after": l.status_after,
                "notes": l.notes,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }
