"""API routes for Module 16: Platform Administration & Governance."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.session import get_db
from app.models.achievements import AchievementDefinition, PointTransaction, UserAchievement
from app.models.campus_and_learning import CampusEvent, EventRegistration
from app.models.credentials import (
    CareerReadinessSnapshot,
    CredentialRecord,
)
from app.models.ecosystem import (
    AuditLog,
    DiscussionPost,
    MentorProfile,
    ModerationReport,
)
from app.models.opportunities import Opportunity, OpportunityApplication
from app.models.passport import Certificate
from app.models.student_projects import EvidenceReview, ProjectEvidence, StudentProject
from app.models.user import StudentProfile, User
from app.services.achievement_service import award_points, evaluate_achievements
from app.services.career_intelligence_service import recalculate_readiness_on_event
from app.services.credential_service import (
    issue_or_get_credential,
    transition_credential_status,
)

router = APIRouter(prefix="/admin", tags=["administration"])

ADMIN_ROLES = ("admin", "super_admin", "institution_admin", "campus_admin", "dept_admin")
REVIEWER_ROLES = (*ADMIN_ROLES, "faculty", "reviewer")
ALLOWED_ROLES = {"student", "mentor", "faculty", "reviewer", "dept_admin", "institution_admin", "campus_admin", "admin", "super_admin"}


class UserStatusUpdateRequest(BaseModel):
    is_active: bool | None = None
    role: str | None = Field(default=None, max_length=32)


class MentorStatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(active|paused|suspended)$")


class CertificateReviewRequest(BaseModel):
    decision: str = Field(..., pattern="^(verified|rejected|revoked)$")
    remarks: str = Field(default="", max_length=500)


class ProjectEvidenceReviewRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    remarks: str = Field(default="", max_length=500)


class ModerationResolveRequest(BaseModel):
    action: str = Field(..., pattern="^(resolved_hide|resolved_keep|dismissed)$")
    resolution_note: str = Field(default="", max_length=500)


class AchievementCreateRequest(BaseModel):
    slug: str = Field(..., min_length=3, max_length=80)
    name: str = Field(..., min_length=3, max_length=140)
    description: str = Field(..., min_length=5, max_length=500)
    category: str = Field(default="milestone", max_length=48)
    criteria_type: str = Field(..., min_length=3, max_length=48)
    criteria_threshold: int = Field(default=1, ge=1, le=1000)
    points: int = Field(default=50, ge=0, le=5000)
    badge_icon: str = Field(default="award", max_length=48)


class AchievementUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=140)
    description: str | None = Field(default=None, min_length=5, max_length=500)
    criteria_threshold: int | None = Field(default=None, ge=1, le=1000)
    points: int | None = Field(default=None, ge=0, le=5000)


def _assert_same_institution_or_super(actor: User, target_institution_id: UUID | None) -> None:
    if actor.role == "super_admin" or actor.role == "admin":
        return
    if actor.institution_id and target_institution_id and actor.institution_id != target_institution_id:
        raise HTTPException(status_code=403, detail="Cross-institution management is forbidden.")


@router.get("/overview")
def get_admin_overview(
    _actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    students_count = int(db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0)
    mentors_count = int(db.scalar(select(func.count(MentorProfile.id))) or 0)
    pending_certs = int(
        db.scalar(select(func.count(Certificate.id)).where(Certificate.verification_status == "pending")) or 0
    )
    pending_projects = int(
        db.scalar(select(func.count(ProjectEvidence.id)).where(ProjectEvidence.status == "pending")) or 0
    )
    active_opps = int(
        db.scalar(select(func.count(Opportunity.id)).where(Opportunity.status == "active")) or 0
    )
    active_events = int(
        db.scalar(select(func.count(CampusEvent.id)).where(CampusEvent.is_active.is_(True))) or 0
    )
    open_reports = int(
        db.scalar(select(func.count(ModerationReport.id)).where(ModerationReport.status == "open")) or 0
    )
    verified_creds = int(
        db.scalar(select(func.count(CredentialRecord.id)).where(CredentialRecord.status == "verified")) or 0
    )
    avg_readiness = db.scalar(select(func.avg(CareerReadinessSnapshot.total_score)))
    return {
        "students_count": students_count,
        "mentors_count": mentors_count,
        "pending_certificates": pending_certs,
        "pending_project_evidences": pending_projects,
        "active_opportunities": active_opps,
        "active_campus_events": active_events,
        "open_moderation_reports": open_reports,
        "verified_credentials": verified_creds,
        "average_readiness_score": round(float(avg_readiness), 2) if avg_readiness is not None else 0.0,
    }


@router.get("/students")
def list_students(
    q: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(User, StudentProfile)
        .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        .order_by(User.created_at.desc())
        .limit(limit)
    )
    if actor.role not in {"super_admin", "admin"} and actor.institution_id:
        stmt = stmt.where((User.institution_id == actor.institution_id) | (User.institution_id.is_(None)))

    rows = db.execute(stmt).all()
    q_lower = q.strip().lower() if q else None
    result = []
    for u, prof in rows:
        if q_lower and q_lower not in u.full_name.lower() and q_lower not in u.email.lower():
            continue
        result.append(
            {
                "id": str(u.id),
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role,
                "is_active": u.is_active,
                "email_verified": u.email_verified,
                "target_career_slug": prof.target_career_slug if prof else None,
                "institution_name": prof.institution_name if prof else None,
                "created_at": u.created_at.isoformat(),
            }
        )
    return result


@router.patch("/students/{user_id}/status")
def update_student_status_or_role(
    user_id: UUID,
    payload: UserStatusUpdateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    _assert_same_institution_or_super(actor, user.institution_id)

    if payload.role is not None:
        if actor.role not in {"super_admin", "admin"}:
            raise HTTPException(status_code=403, detail="Only super/platform admins can change user roles.")
        if payload.role not in ALLOWED_ROLES:
            raise HTTPException(status_code=400, detail="Unsupported role value.")
        user.role = payload.role
    if payload.is_active is not None:
        if user.id == actor.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account.")
        user.is_active = payload.is_active

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="admin_user_updated",
            resource_type="user",
            resource_id=str(user.id),
            institution_id=user.institution_id,
            details_json={"role": user.role, "is_active": user.is_active},
        )
    )
    db.commit()
    return {"id": str(user.id), "role": user.role, "is_active": user.is_active}


@router.get("/mentors")
def list_mentors_admin(
    _actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(MentorProfile, User)
        .join(User, User.id == MentorProfile.user_id)
        .order_by(MentorProfile.created_at.desc())
    ).all()
    return [
        {
            "id": str(mp.id),
            "user_id": str(u.id),
            "full_name": u.full_name,
            "email": u.email,
            "headline": mp.headline,
            "expertise_domains": mp.expertise_domains_json or [],
            "is_peer_mentor": mp.is_peer_mentor,
            "status": mp.status,
            "is_available": mp.is_available,
        }
        for mp, u in rows
    ]


@router.patch("/mentors/{mentor_id}")
def update_mentor_status_admin(
    mentor_id: UUID,
    payload: MentorStatusUpdateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    mp = db.scalar(select(MentorProfile).where(MentorProfile.id == mentor_id))
    if mp is None:
        raise HTTPException(status_code=404, detail="Mentor profile not found.")
    mp.status = payload.status
    mp.is_available = payload.status == "active"
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="admin_mentor_status_updated",
            resource_type="mentor_profile",
            resource_id=str(mp.id),
            institution_id=actor.institution_id,
            details_json={"status": mp.status},
        )
    )
    db.commit()
    return {"id": str(mp.id), "status": mp.status, "is_available": mp.is_available}


@router.get("/verifications/certificates")
def list_certificates_for_verification(
    status_filter: str = Query(default="pending"),
    _actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(Certificate, User)
        .join(User, User.id == Certificate.user_id)
        .order_by(Certificate.created_at.desc())
    )
    if status_filter != "all":
        stmt = stmt.where(Certificate.verification_status == status_filter)
    rows = db.execute(stmt).all()
    creds_by_ref = {
        c.reference_id: c
        for c in db.scalars(
            select(CredentialRecord).where(CredentialRecord.credential_type == "certificate")
        ).all()
    }
    return [
        {
            "id": str(cert.id),
            "title": cert.title,
            "issuer": cert.issuer,
            "issue_date": cert.issue_date.isoformat() if cert.issue_date else None,
            "expires_at": cert.expires_at.isoformat() if cert.expires_at else None,
            "file_url": cert.file_url,
            "verification_status": cert.verification_status,
            "review_remarks": cert.review_remarks,
            "student_name": u.full_name,
            "student_email": u.email,
            "credential_code": creds_by_ref[cert.id].credential_code if cert.id in creds_by_ref else None,
            "credential_id": str(creds_by_ref[cert.id].id) if cert.id in creds_by_ref else None,
        }
        for cert, u in rows
    ]


@router.post("/verifications/certificates/{certificate_id}/review")
def review_certificate(
    certificate_id: UUID,
    payload: CertificateReviewRequest,
    actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    cert = db.scalar(select(Certificate).where(Certificate.id == certificate_id))
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found.")

    cert.verification_status = payload.decision
    if payload.remarks:
        cert.review_remarks = payload.remarks

    cred = issue_or_get_credential(
        db,
        user_id=cert.user_id,
        credential_type="certificate",
        reference_id=cert.id,
        title=cert.title,
        issuer_name=cert.issuer,
        description=f"Certificate issued by {cert.issuer}",
        initial_status="pending",
        actor_user_id=actor.id,
    )
    transition_credential_status(
        db,
        credential=cred,
        new_status=payload.decision,
        actor=actor,
        remarks=payload.remarks,
    )
    if payload.decision == "verified":
        award_points(
            db,
            user_id=cert.user_id,
            points=35,
            reason=f"Verified certificate: {cert.title}",
            reference_type="certificate_verified",
            reference_id=str(cert.id),
            idempotency_key=f"cert_verified:{cert.id}",
        )
        evaluate_achievements(db, user_id=cert.user_id)

    db.commit()
    student = db.scalar(select(User).where(User.id == cert.user_id))
    if student:
        recalculate_readiness_on_event(db, student, trigger_source=f"certificate_{payload.decision}")

    return {
        "id": str(cert.id),
        "verification_status": cert.verification_status,
        "credential_code": cred.credential_code,
        "review_remarks": cert.review_remarks,
    }


@router.get("/verifications/projects")
def list_project_evidences_for_review(
    status_filter: str = Query(default="pending"),
    _actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(ProjectEvidence, StudentProject, User)
        .join(StudentProject, StudentProject.id == ProjectEvidence.project_id)
        .join(User, User.id == StudentProject.user_id)
        .order_by(ProjectEvidence.created_at.desc())
    )
    if status_filter != "all":
        stmt = stmt.where(ProjectEvidence.status == status_filter)
    rows = db.execute(stmt).all()
    return [
        {
            "id": str(ev.id),
            "project_id": str(proj.id),
            "project_title": proj.title,
            "project_category": proj.category,
            "student_name": u.full_name,
            "student_email": u.email,
            "evidence_type": ev.evidence_type,
            "evidence_url": ev.evidence_url,
            "description": ev.description,
            "status": ev.status,
            "created_at": ev.created_at.isoformat(),
        }
        for ev, proj, u in rows
    ]


@router.post("/verifications/projects/{evidence_id}/review")
def review_project_evidence_admin(
    evidence_id: UUID,
    payload: ProjectEvidenceReviewRequest,
    actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    ev = db.scalar(select(ProjectEvidence).where(ProjectEvidence.id == evidence_id))
    if ev is None:
        raise HTTPException(status_code=404, detail="Project evidence not found.")
    proj = db.scalar(select(StudentProject).where(StudentProject.id == ev.project_id))
    if proj is None:
        raise HTTPException(status_code=404, detail="Parent project not found.")

    ev.status = payload.decision
    db.add(
        EvidenceReview(
            evidence_id=ev.id,
            reviewer_id=actor.id,
            status=payload.decision,
            remarks=payload.remarks or f"Reviewed by {actor.full_name}",
        )
    )
    cred_code = None
    if payload.decision == "approved":
        cred = issue_or_get_credential(
            db,
            user_id=proj.user_id,
            credential_type="project_evidence",
            reference_id=ev.id,
            title=f"Verified Project: {proj.title}",
            issuer_name="CAMPUS 360 Faculty Review Board",
            description=ev.description or proj.description[:200],
            initial_status="verified",
            actor_user_id=actor.id,
            remarks=payload.remarks or "Project evidence approved",
        )
        cred_code = cred.credential_code
        award_points(
            db,
            user_id=proj.user_id,
            points=60,
            reason=f"Verified project evidence: {proj.title}",
            reference_type="project_evidence",
            reference_id=str(ev.id),
            idempotency_key=f"project_ev_approved:{ev.id}",
        )
        evaluate_achievements(db, user_id=proj.user_id)

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action=f"project_evidence_{payload.decision}",
            resource_type="project_evidence",
            resource_id=str(ev.id),
            institution_id=actor.institution_id,
            details_json={"project_id": str(proj.id)},
        )
    )
    db.commit()

    student = db.scalar(select(User).where(User.id == proj.user_id))
    if student:
        recalculate_readiness_on_event(db, student, trigger_source=f"project_{payload.decision}")

    return {
        "id": str(ev.id),
        "status": ev.status,
        "credential_code": cred_code,
    }


@router.get("/moderation/reports")
def list_moderation_reports(
    status_filter: str = Query(default="open"),
    _actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = (
        select(ModerationReport, User)
        .join(User, User.id == ModerationReport.reporter_id)
        .order_by(ModerationReport.created_at.desc())
    )
    if status_filter != "all":
        stmt = stmt.where(ModerationReport.status == status_filter)
    rows = db.execute(stmt).all()
    return [
        {
            "id": str(rep.id),
            "target_type": rep.target_type,
            "target_id": str(rep.target_id),
            "reason": rep.reason,
            "status": rep.status,
            "reporter_name": u.full_name,
            "created_at": rep.created_at.isoformat(),
        }
        for rep, u in rows
    ]


@router.post("/moderation/reports/{report_id}/resolve")
def resolve_moderation_report(
    report_id: UUID,
    payload: ModerationResolveRequest,
    actor: User = Depends(require_roles(*REVIEWER_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    rep = db.scalar(select(ModerationReport).where(ModerationReport.id == report_id))
    if rep is None:
        raise HTTPException(status_code=404, detail="Moderation report not found.")

    rep.status = "dismissed" if payload.action == "dismissed" else "resolved"
    rep.reviewed_by = actor.id
    if payload.action == "resolved_hide" and rep.target_type == "discussion_post":
        post = db.scalar(select(DiscussionPost).where(DiscussionPost.id == rep.target_id))
        if post is not None:
            post.is_hidden = True

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="moderation_report_resolved",
            resource_type="moderation_report",
            resource_id=str(rep.id),
            institution_id=actor.institution_id,
            details_json={"action": payload.action, "note": payload.resolution_note},
        )
    )
    db.commit()
    return {"id": str(rep.id), "status": rep.status, "action": payload.action}


@router.get("/achievements")
def list_achievements_config(
    _actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    defs = db.scalars(select(AchievementDefinition).order_by(AchievementDefinition.points.asc())).all()
    return [
        {
            "id": str(d.id),
            "slug": d.slug,
            "name": d.name,
            "description": d.description,
            "category": d.category,
            "criteria_type": d.criteria_type,
            "criteria_threshold": d.criteria_threshold,
            "points": d.points,
            "badge_icon": d.badge_icon,
        }
        for d in defs
    ]


@router.post("/achievements", status_code=status.HTTP_201_CREATED)
def create_achievement_definition(
    payload: AchievementCreateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    existing = db.scalar(select(AchievementDefinition).where(AchievementDefinition.slug == payload.slug))
    if existing:
        raise HTTPException(status_code=409, detail="Achievement slug already exists.")
    ad = AchievementDefinition(**payload.model_dump())
    db.add(ad)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="achievement_created",
            resource_type="achievement_definition",
            resource_id=str(ad.id),
            institution_id=actor.institution_id,
            details_json={"slug": ad.slug, "points": ad.points},
        )
    )
    db.commit()
    db.refresh(ad)
    return {"id": str(ad.id), "slug": ad.slug, "name": ad.name, "points": ad.points}


@router.patch("/achievements/{achievement_id}")
def update_achievement_definition(
    achievement_id: UUID,
    payload: AchievementUpdateRequest,
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    ad = db.scalar(select(AchievementDefinition).where(AchievementDefinition.id == achievement_id))
    if ad is None:
        raise HTTPException(status_code=404, detail="Achievement definition not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(ad, field, val)
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="achievement_updated",
            resource_type="achievement_definition",
            resource_id=str(ad.id),
            institution_id=actor.institution_id,
        )
    )
    db.commit()
    return {"id": str(ad.id), "slug": ad.slug, "points": ad.points, "criteria_threshold": ad.criteria_threshold}


@router.get("/analytics/campus")
def get_campus_engagement_analytics(
    _actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> dict:
    total_apps = int(db.scalar(select(func.count(OpportunityApplication.id))) or 0)
    selected_apps = int(
        db.scalar(
            select(func.count(OpportunityApplication.id)).where(
                OpportunityApplication.status.in_(["SHORTLISTED", "SELECTED"])
            )
        )
        or 0
    )
    event_regs = int(
        db.scalar(select(func.count(EventRegistration.id)).where(EventRegistration.status != "cancelled")) or 0
    )
    achievements_earned = int(db.scalar(select(func.count(UserAchievement.id))) or 0)
    total_points_awarded = int(db.scalar(select(func.coalesce(func.sum(PointTransaction.points), 0))) or 0)

    readiness_rows = db.scalars(select(CareerReadinessSnapshot.total_score)).all()
    tiers = {"Career Ready": 0, "Interview Ready": 0, "Developing": 0, "Foundation": 0}
    for s in readiness_rows:
        if s >= 85:
            tiers["Career Ready"] += 1
        elif s >= 65:
            tiers["Interview Ready"] += 1
        elif s >= 40:
            tiers["Developing"] += 1
        else:
            tiers["Foundation"] += 1

    return {
        "total_opportunity_applications": total_apps,
        "shortlisted_or_selected": selected_apps,
        "event_registrations": event_regs,
        "achievements_earned": achievements_earned,
        "total_points_awarded": total_points_awarded,
        "readiness_tier_distribution": tiers,
    }


@router.get("/reports/export")
def export_admin_report(
    report_type: str = Query(default="students", pattern="^(students|credentials|readiness)$"),
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> Response:
    rows: list[dict] = []
    if report_type == "students":
        data = db.execute(
            select(User, StudentProfile)
            .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
            .where(User.role == "student")
        ).all()
        rows = [
            {
                "full_name": u.full_name,
                "email": u.email,
                "is_active": u.is_active,
                "target_career": p.target_career_slug if p else "",
                "institution": p.institution_name if p else "",
            }
            for u, p in data
        ]
    elif report_type == "credentials":
        data = db.execute(
            select(CredentialRecord, User).join(User, User.id == CredentialRecord.user_id)
        ).all()
        rows = [
            {
                "credential_code": c.credential_code,
                "type": c.credential_type,
                "title": c.title,
                "issuer": c.issuer_name,
                "status": c.status,
                "holder": u.full_name,
                "issued_at": c.issued_at.isoformat(),
            }
            for c, u in data
        ]
    else:
        data = db.execute(
            select(CareerReadinessSnapshot, User)
            .join(User, User.id == CareerReadinessSnapshot.user_id)
            .order_by(CareerReadinessSnapshot.created_at.desc())
            .limit(200)
        ).all()
        rows = [
            {
                "student": u.full_name,
                "total_score": s.total_score,
                "verified_skills": s.verified_skills_score,
                "assessments": s.assessments_score,
                "projects": s.projects_score,
                "certificates": s.certificates_score,
                "placement": s.placement_score,
                "roadmap": s.roadmap_score,
                "recorded_at": s.created_at.isoformat(),
            }
            for s, u in data
        ]

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="admin_report_exported",
            resource_type="report",
            resource_id=report_type,
            institution_id=actor.institution_id,
            details_json={"format": format, "row_count": len(rows)},
        )
    )
    db.commit()

    if format == "json":
        import json

        return Response(
            content=json.dumps({"report_type": report_type, "count": len(rows), "rows": rows}, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="campus360_{report_type}_report.json"'},
        )

    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    else:
        buf.write("message\nNo records available\n")
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="campus360_{report_type}_report.csv"'},
    )


@router.get("/audit-logs")
def get_admin_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    _actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(AuditLog, User)
        .outerjoin(User, User.id == AuditLog.actor_user_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": str(log.id),
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "actor_name": u.full_name if u else "System",
            "actor_role": u.role if u else None,
            "metadata": log.details_json or {},
            "created_at": log.created_at.isoformat(),
        }
        for log, u in rows
    ]
