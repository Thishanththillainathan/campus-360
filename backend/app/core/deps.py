from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import RevokedToken, User

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Could not validate credentials") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """Validate Bearer JWT signature, expiry, and revocation status."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Authentication required")

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Session expired. Please log in again.")
    except jwt.PyJWTError:
        raise _unauthorized("Invalid authentication token")

    jti = payload.get("jti")
    if not jti:
        raise _unauthorized("Invalid authentication token")

    revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if revoked is not None:
        raise _unauthorized("Session has been logged out")

    return payload


def get_current_user(
    payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Extract and load the authenticated User from the validated JWT subject."""
    sub = payload.get("sub")
    try:
        user_id = UUID(str(sub))
    except ValueError:
        raise _unauthorized("Invalid authentication token")

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise _unauthorized("Authentication required")

    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated User when a valid Bearer token is present, otherwise None."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        return None
    jti = payload.get("jti")
    if not jti:
        return None
    if db.scalar(select(RevokedToken).where(RevokedToken.jti == jti)) is not None:
        return None
    try:
        user_id = UUID(str(payload.get("sub")))
    except ValueError:
        return None
    user = db.scalar(select(User).where(User.id == user_id))
    return user if (user is not None and user.is_active) else None


def require_roles(*allowed_roles: str):
    """Dependency enforcing that the authenticated user holds one of `allowed_roles`."""

    def _role_guard(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action.",
            )
        return current_user

    return _role_guard


def assert_reviewer_tenant_access(reviewer: User, student: User | None) -> None:
    """Enforce that a reviewer cannot self-review or cross institution tenant boundaries."""
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student account not found.",
        )
    if reviewer.id == student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot review or verify your own submission.",
        )
    if reviewer.role == "super_admin":
        return
    if student.institution_id is not None and reviewer.institution_id != student.institution_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-institution submission review is forbidden.",
        )
    if reviewer.institution_id is not None and student.institution_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institution-scoped reviewers cannot review external student submissions.",
        )
