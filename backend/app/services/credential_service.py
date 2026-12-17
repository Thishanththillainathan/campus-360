"""Service layer for Module 10: Verified Digital Credentials, QR integrity, and revocation."""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.credentials import CredentialRecord, CredentialVerificationLog
from app.models.ecosystem import AuditLog
from app.models.passport import Certificate, SkillPassport
from app.models.user import User

PREFIX_BY_TYPE = {
    "certificate": "CERT",
    "project_evidence": "PROJ",
    "achievement": "ACHV",
    "passport": "PASS",
    "learning_milestone": "MILE",
}


def _compute_verification_hash(
    *,
    credential_code: str,
    user_id: UUID,
    credential_type: str,
    reference_id: UUID,
    title: str,
    issuer_name: str,
) -> str:
    payload = f"{credential_code}|{user_id}|{credential_type}|{reference_id}|{title}|{issuer_name}"
    return hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _generate_credential_code(credential_type: str, reference_id: UUID) -> str:
    prefix = PREFIX_BY_TYPE.get(credential_type, "CRED")
    short = hashlib.sha256(f"{credential_type}:{reference_id}".encode("utf-8")).hexdigest()[:10].upper()
    return f"C360-{prefix}-{short}"


def issue_or_get_credential(
    db: Session,
    *,
    user_id: UUID,
    credential_type: str,
    reference_id: UUID,
    title: str,
    issuer_name: str,
    description: str = "",
    initial_status: str = "pending",
    expires_at: datetime | None = None,
    actor_user_id: UUID | None = None,
    remarks: str | None = None,
) -> CredentialRecord:
    """Create a verifiable credential record idempotently (prevents duplicate issuance)."""
    existing = db.scalar(
        select(CredentialRecord).where(
            CredentialRecord.user_id == user_id,
            CredentialRecord.credential_type == credential_type,
            CredentialRecord.reference_id == reference_id,
        )
    )
    if existing is not None:
        return existing

    code = _generate_credential_code(credential_type, reference_id)
    vhash = _compute_verification_hash(
        credential_code=code,
        user_id=user_id,
        credential_type=credential_type,
        reference_id=reference_id,
        title=title.strip(),
        issuer_name=issuer_name.strip(),
    )
    now = datetime.now(timezone.utc)
    rec = CredentialRecord(
        credential_code=code,
        user_id=user_id,
        credential_type=credential_type,
        reference_id=reference_id,
        title=title.strip(),
        issuer_name=issuer_name.strip(),
        description=description.strip(),
        issued_at=now,
        expires_at=expires_at,
        status=initial_status,
        verification_hash=vhash,
        reviewed_by=actor_user_id if initial_status == "verified" else None,
        reviewed_at=now if initial_status == "verified" else None,
        review_remarks=remarks,
    )
    db.add(rec)
    db.flush()
    db.add(
        CredentialVerificationLog(
            credential_id=rec.id,
            action="issued",
            actor_user_id=actor_user_id,
            status_before=None,
            status_after=initial_status,
            notes=remarks or f"Credential issued ({credential_type})",
        )
    )
    return rec


def transition_credential_status(
    db: Session,
    *,
    credential: CredentialRecord,
    new_status: str,
    actor: User,
    remarks: str = "",
    expires_at: datetime | None = None,
) -> CredentialRecord:
    """Authorized verification/rejection/revocation transition with full audit trail."""
    if new_status not in {"verified", "rejected", "revoked", "pending"}:
        raise HTTPException(status_code=400, detail="Invalid credential status transition.")

    now = datetime.now(timezone.utc)
    before = credential.status
    credential.status = new_status
    credential.reviewed_by = actor.id
    credential.reviewed_at = now
    if remarks:
        credential.review_remarks = remarks
    if expires_at is not None:
        credential.expires_at = expires_at
    if new_status == "revoked":
        credential.revoked_at = now
        credential.revoked_reason = remarks or "Revoked by platform reviewer."
    elif new_status == "verified":
        credential.revoked_at = None
        credential.revoked_reason = None

    action = {
        "verified": "verified",
        "rejected": "rejected",
        "revoked": "revoked",
        "pending": "reset_pending",
    }[new_status]

    db.add(
        CredentialVerificationLog(
            credential_id=credential.id,
            action=action,
            actor_user_id=actor.id,
            status_before=before,
            status_after=new_status,
            notes=remarks or f"Status transitioned from {before} to {new_status}",
        )
    )
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action=f"credential_{action}",
            resource_type="credential_record",
            resource_id=str(credential.id),
            institution_id=actor.institution_id,
            details_json={
                "credential_code": credential.credential_code,
                "status_before": before,
                "status_after": new_status,
            },
        )
    )

    if credential.credential_type == "certificate":
        cert = db.scalar(select(Certificate).where(Certificate.id == credential.reference_id))
        if cert is not None:
            cert.verification_status = new_status
            if remarks:
                cert.review_remarks = remarks
            if expires_at is not None:
                cert.expires_at = expires_at.date()

    return credential


def build_public_verification_payload(db: Session, credential_code: str) -> dict:
    """Verify credential cryptographic hash, revocation, and expiry without exposing student PII."""
    rec = db.scalar(
        select(CredentialRecord).where(CredentialRecord.credential_code == credential_code.strip())
    )
    if rec is None:
        raise HTTPException(status_code=404, detail="Credential code not found.")

    holder = db.scalar(select(User).where(User.id == rec.user_id))
    passport = db.scalar(select(SkillPassport).where(SkillPassport.user_id == rec.user_id))

    expected_hash = _compute_verification_hash(
        credential_code=rec.credential_code,
        user_id=rec.user_id,
        credential_type=rec.credential_type,
        reference_id=rec.reference_id,
        title=rec.title,
        issuer_name=rec.issuer_name,
    )
    hash_valid = hmac.compare_digest(expected_hash, rec.verification_hash)

    now = datetime.now(timezone.utc)
    is_expired = rec.expires_at is not None and rec.expires_at.astimezone(timezone.utc) < now
    effective_status = "expired" if (rec.status == "verified" and is_expired) else rec.status
    is_authentic = bool(hash_valid and effective_status == "verified")

    # Record public lookup audit log cleanly
    db.add(
        CredentialVerificationLog(
            credential_id=rec.id,
            action="public_lookup",
            actor_user_id=None,
            status_before=rec.status,
            status_after=effective_status,
            notes="Public QR/code verification check",
        )
    )
    db.commit()

    return {
        "credential_code": rec.credential_code,
        "credential_type": rec.credential_type,
        "title": rec.title,
        "issuer_name": rec.issuer_name,
        "description": rec.description,
        "holder_name": holder.full_name if holder else "CAMPUS 360 Student",
        "holder_university": passport.university if passport else None,
        "holder_department": passport.department if passport else None,
        "passport_slug": passport.slug if (passport and passport.visibility == "public") else None,
        "status": effective_status,
        "is_authentic": is_authentic,
        "integrity_verified": hash_valid,
        "issued_at": rec.issued_at.isoformat(),
        "expires_at": rec.expires_at.isoformat() if rec.expires_at else None,
        "reviewed_at": rec.reviewed_at.isoformat() if rec.reviewed_at else None,
        "revoked_at": rec.revoked_at.isoformat() if rec.revoked_at else None,
        "revoked_reason": rec.revoked_reason if rec.status == "revoked" else None,
        "qr_svg_url": f"/api/v1/credentials/verify/{rec.credential_code}/qr.svg",
    }
