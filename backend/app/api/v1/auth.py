from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import (
    get_current_token_payload,
    get_current_user,
    get_optional_current_user,
)
from app.core.limiter import limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.email.notifications import (
    notify_admins_of_event,
    send_password_reset_email_for_user,
    send_verification_email_for_user,
)
from app.email.service import hash_action_token
from app.models.ecosystem import AuditLog
from app.models.email_automation import EmailActionToken
from app.models.user import RevokedToken, StudentProfile, User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
    VerifyEmailResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _to_user_response(user: User) -> UserResponse:
    onboarding_completed = user.profile.onboarding_completed if user.profile else False
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        email_verified=user.email_verified,
        onboarding_completed=onboarding_completed,
        created_at=user.created_at,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register(
    request: Request,
    payload: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TokenResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
    )
    profile = StudentProfile(user=user, weekly_hours=10, onboarding_completed=False)
    db.add(user)
    db.add(profile)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    db.refresh(user)
    send_verification_email_for_user(db, user, background_tasks=background_tasks)
    notify_admins_of_event(
        db,
        institution_id=user.institution_id,
        event_key=f"admin_reg:{user.id}",
        event_title="New student account registered",
        detail_rows=[
            ("User ID", str(user.id)),
            ("Role", user.role),
            ("Verification Status", "Pending"),
        ],
        app_path="/governance",
        background_tasks=background_tasks,
    )

    token, _, _ = create_access_token(str(user.id))
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_response(user),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("15/minute")
def login(
    request: Request,
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive.",
        )

    token, _, _ = create_access_token(str(user.id))
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_response(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    current_user: User = Depends(get_current_user),
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> MessageResponse:
    jti = str(token_payload["jti"])
    exp_ts = int(token_payload["exp"])
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)

    existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if existing is None:
        db.add(RevokedToken(jti=jti, user_id=current_user.id, expires_at=expires_at))
        db.commit()

    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return _to_user_response(current_user)


@router.post("/verify-email", response_model=VerifyEmailResponse)
@limiter.limit("10/minute")
def verify_email(
    request: Request,
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> VerifyEmailResponse:
    token_hash = hash_action_token(payload.token.strip())
    token_row = db.scalar(
        select(EmailActionToken).where(
            EmailActionToken.token_hash == token_hash,
            EmailActionToken.purpose == "email_verification",
        )
    )
    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token.",
        )
    if token_row.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link has already been used.",
        )
    now = datetime.now(timezone.utc)
    if token_row.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification link has expired. Please request a new one.",
        )

    user = db.scalar(select(User).where(User.id == token_row.user_id))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token.",
        )

    user.email_verified = True
    user.email_verified_at = now
    token_row.used_at = now
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="email_verified",
            resource_type="user",
            resource_id=str(user.id),
            institution_id=user.institution_id,
        )
    )
    db.commit()
    return VerifyEmailResponse(message="Email verified successfully.", email_verified=True)


@router.post("/resend-verification", response_model=MessageResponse)
@limiter.limit("3/minute")
def resend_verification(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: ResendVerificationRequest | None = None,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    target_user = current_user
    if target_user is None and payload is not None and payload.email is not None:
        target_user = db.scalar(select(User).where(User.email == payload.email))

    if target_user is not None and target_user.is_active and not target_user.email_verified:
        send_verification_email_for_user(db, target_user, background_tasks=background_tasks)

    return MessageResponse(
        message="If an unverified account exists for that email, a verification link has been sent."
    )


@router.post("/forgot-password", response_model=MessageResponse)
@limiter.limit("5/minute")
def forgot_password(
    request: Request,
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MessageResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is not None and user.is_active:
        send_password_reset_email_for_user(db, user, background_tasks=background_tasks)

    return MessageResponse(
        message="If an account exists for this email, a password reset link has been sent."
    )


@router.post("/reset-password", response_model=MessageResponse)
@limiter.limit("5/minute")
def reset_password(
    request: Request,
    payload: ResetPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MessageResponse:
    token_hash = hash_action_token(payload.token.strip())
    token_row = db.scalar(
        select(EmailActionToken).where(
            EmailActionToken.token_hash == token_hash,
            EmailActionToken.purpose == "password_reset",
        )
    )
    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )
    if token_row.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link has already been used.",
        )
    now = datetime.now(timezone.utc)
    if token_row.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset link has expired. Please request a new one.",
        )

    user = db.scalar(select(User).where(User.id == token_row.user_id))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user.hashed_password = hash_password(payload.new_password)
    token_row.used_at = now
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="password_reset_completed",
            resource_type="user",
            resource_id=str(user.id),
            institution_id=user.institution_id,
        )
    )
    db.commit()

    notify_admins_of_event(
        db,
        institution_id=user.institution_id,
        event_key=f"admin_pwd_reset:{token_row.id}",
        event_title="Security notice: account password reset completed",
        detail_rows=[
            ("User ID", str(user.id)),
            ("Action", "Password reset via verified single-use token"),
        ],
        app_path="/governance",
        background_tasks=background_tasks,
    )
    return MessageResponse(message="Password reset successfully. You can now sign in.")
