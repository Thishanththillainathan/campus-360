from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.career import CareerPath
from app.models.taxonomy import (
    Department,
    Discipline,
    EducationDomain,
    Qualification,
    Specialization,
)
from app.models.user import StudentProfile, User
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest

router = APIRouter(prefix="/profile", tags=["profile"])


def _ensure_profile(user: User, db: Session) -> StudentProfile:
    if user.profile is not None:
        return user.profile
    profile = StudentProfile(user_id=user.id, weekly_hours=10, onboarding_completed=False)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def _to_profile_response(user: User, profile: StudentProfile) -> ProfileResponse:
    return ProfileResponse(
        id=profile.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        college=profile.college,
        degree=profile.degree,
        department=profile.department,
        domain_id=profile.domain_id,
        discipline_id=profile.discipline_id,
        qualification_id=profile.qualification_id,
        department_id=profile.department_id,
        specialization_id=profile.specialization_id,
        pathway_type=profile.pathway_type,
        academic_year=profile.academic_year,
        semester=profile.semester,
        target_career_slug=profile.target_career_slug,
        weekly_hours=profile.weekly_hours,
        career_goals=profile.career_goals,
        interests=profile.interests,
        onboarding_completed=profile.onboarding_completed,
        updated_at=profile.updated_at,
    )


def _validate_taxonomy_links(db: Session, profile: StudentProfile) -> None:
    """Ensure selected taxonomy hierarchy links satisfy valid parent-child containment."""
    if profile.domain_id is not None:
        dom = db.scalar(select(EducationDomain).where(EducationDomain.id == profile.domain_id))
        if dom is None:
            raise HTTPException(status_code=422, detail="Selected education domain not found.")
    if profile.discipline_id is not None:
        disc = db.scalar(select(Discipline).where(Discipline.id == profile.discipline_id))
        if disc is None:
            raise HTTPException(status_code=422, detail="Selected discipline not found.")
        if profile.domain_id is not None and disc.domain_id != profile.domain_id:
            raise HTTPException(
                status_code=422,
                detail="Discipline does not belong to the selected education domain.",
            )
    if profile.qualification_id is not None:
        qual = db.scalar(select(Qualification).where(Qualification.id == profile.qualification_id))
        if qual is None:
            raise HTTPException(status_code=422, detail="Selected qualification not found.")
        if profile.discipline_id is not None and qual.discipline_id != profile.discipline_id:
            raise HTTPException(
                status_code=422,
                detail="Qualification does not belong to the selected discipline.",
            )
    if profile.department_id is not None:
        dept = db.scalar(select(Department).where(Department.id == profile.department_id))
        if dept is None:
            raise HTTPException(status_code=422, detail="Selected department not found.")
        if profile.discipline_id is not None and dept.discipline_id != profile.discipline_id:
            raise HTTPException(
                status_code=422,
                detail="Department does not belong to the selected discipline.",
            )
    if profile.specialization_id is not None:
        spec = db.scalar(select(Specialization).where(Specialization.id == profile.specialization_id))
        if spec is None:
            raise HTTPException(status_code=422, detail="Selected specialization not found.")
        if profile.department_id is not None and spec.department_id != profile.department_id:
            raise HTTPException(
                status_code=422,
                detail="Specialization does not belong to the selected department.",
            )


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    profile = _ensure_profile(current_user, db)
    return _to_profile_response(current_user, profile)


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    profile = _ensure_profile(current_user, db)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if "college" in payload.model_fields_set:
        profile.college = payload.college
    if "degree" in payload.model_fields_set:
        profile.degree = payload.degree
    if "department" in payload.model_fields_set:
        profile.department = payload.department
    if "domain_id" in payload.model_fields_set:
        profile.domain_id = payload.domain_id
    if "discipline_id" in payload.model_fields_set:
        profile.discipline_id = payload.discipline_id
    if "qualification_id" in payload.model_fields_set:
        profile.qualification_id = payload.qualification_id
    if "department_id" in payload.model_fields_set:
        profile.department_id = payload.department_id
    if "specialization_id" in payload.model_fields_set:
        profile.specialization_id = payload.specialization_id
    if payload.pathway_type is not None:
        profile.pathway_type = payload.pathway_type
    if "academic_year" in payload.model_fields_set:
        profile.academic_year = payload.academic_year
    if "semester" in payload.model_fields_set:
        profile.semester = payload.semester
    if "target_career_slug" in payload.model_fields_set:
        if payload.target_career_slug is not None:
            career_exists = db.scalar(
                select(CareerPath.id).where(
                    CareerPath.slug == payload.target_career_slug,
                    CareerPath.is_active.is_(True),
                )
            )
            if career_exists is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Unsupported target career selected",
                )
        profile.target_career_slug = payload.target_career_slug
    if "weekly_hours" in payload.model_fields_set:
        profile.weekly_hours = payload.weekly_hours
    if "career_goals" in payload.model_fields_set:
        profile.career_goals = payload.career_goals
    if "interests" in payload.model_fields_set:
        profile.interests = payload.interests

    _validate_taxonomy_links(db, profile)

    # Sync human-readable degree/department names if selected via taxonomy IDs and text omitted
    if profile.qualification_id and not profile.degree:
        qual = db.scalar(select(Qualification).where(Qualification.id == profile.qualification_id))
        if qual:
            profile.degree = qual.name
    if profile.department_id and not profile.department:
        dept = db.scalar(select(Department).where(Department.id == profile.department_id))
        if dept:
            profile.department = dept.name

    if payload.onboarding_completed is not None:
        profile.onboarding_completed = payload.onboarding_completed
    elif profile.target_career_slug and (profile.college or profile.pathway_type != "academic"):
        profile.onboarding_completed = True

    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    return _to_profile_response(current_user, profile)
