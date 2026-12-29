"""Authentication, RBAC helpers, and audit logging."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.entities import AuditLog, Role, User, UserRole
from app.schemas.auth import TokenResponse, UserOut

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_roles(db: Session, user: User) -> list[str]:
    rows = (
        db.query(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user.id)
        .all()
    )
    return sorted({r[0] for r in rows}) or ["learner"]


def user_to_out(db: Session, user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        organization=user.organization,
        job_title=user.job_title,
        roles=get_user_roles(db, user),
        is_active=user.is_active,
        adaptive_difficulty_enabled=user.adaptive_difficulty_enabled,
        hints_enabled=user.hints_enabled,
        preferred_theme=user.preferred_theme,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def ensure_role(db: Session, name: str, description: str = "") -> Role:
    role = db.query(Role).filter(Role.name == name).first()
    if role is None:
        role = Role(name=name, description=description)
        db.add(role)
        db.flush()
    return role


def log_audit(
    db: Session,
    *,
    user_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    severity: str = "info",
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            severity=severity,
            details=details or {},
        )
    )


def issue_tokens(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    roles = get_user_roles(db, user)
    access = create_access_token(user.id, roles, user.token_version)
    refresh = create_refresh_token(user.id, roles, user.token_version)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=user_to_out(db, user),
    )


def register_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    password: str,
    organization: str = "",
    job_title: str = "",
) -> TokenResponse:
    normalized = email.strip().lower()
    if db.query(User).filter(User.email == normalized).first() is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=normalized,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        organization=organization.strip(),
        job_title=job_title.strip(),
        is_active=True,
    )
    db.add(user)
    db.flush()
    learner_role = ensure_role(db, "learner", "Standard simulation learner")
    db.add(UserRole(user_id=user.id, role_id=learner_role.id))
    log_audit(db, user_id=user.id, action="auth.register", resource_type="user", resource_id=user.id)
    db.commit()
    db.refresh(user)
    return issue_tokens(db, user)


def authenticate_user(db: Session, *, email: str, password: str) -> TokenResponse:
    normalized = email.strip().lower()
    user = db.query(User).filter(User.email == normalized).first()
    if user is None or not verify_password(password, user.password_hash):
        log_audit(
            db,
            user_id=user.id if user else None,
            action="auth.login_failed",
            resource_type="user",
            severity="warning",
            details={"email": normalized},
        )
        db.commit()
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise ForbiddenError("Account has been deactivated. Contact an administrator.")

    user.last_login_at = datetime.now(UTC)
    log_audit(db, user_id=user.id, action="auth.login", resource_type="user", resource_id=user.id)
    db.commit()
    db.refresh(user)
    return issue_tokens(db, user)


def refresh_user_tokens(db: Session, *, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Refresh token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid refresh token.") from exc

    user_id = str(payload.get("sub", ""))
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise UnauthorizedError("User account not available.")
    if int(payload.get("ver", -1)) != user.token_version:
        raise UnauthorizedError("Refresh token has been revoked.")

    return issue_tokens(db, user)


def logout_user(db: Session, user: User) -> None:
    user.token_version += 1
    log_audit(db, user_id=user.id, action="auth.logout", resource_type="user", resource_id=user.id)
    db.commit()


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials if credentials else request.query_params.get("token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = decode_token(token, expected_type="access")
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Access token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from exc

    user_id = str(payload.get("sub", ""))
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    if int(payload.get("ver", -1)) != user.token_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked. Please sign in again.")
    return user


def require_roles(*allowed_roles: str):
    def _dependency(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        roles = get_user_roles(db, user)
        if not any(r in roles for r in allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(allowed_roles)}",
            )
        return user

    return _dependency
