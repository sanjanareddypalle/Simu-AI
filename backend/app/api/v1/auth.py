"""Authentication and profile endpoints (/api/v1/auth)."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import hash_password, rate_limiter, verify_password
from app.models.entities import User
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserProfileUpdateRequest,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    get_current_user,
    log_audit,
    logout_user,
    refresh_user_tokens,
    register_user,
    user_to_out,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _check_auth_rate_limit(request: Request) -> None:
    settings = get_settings()
    ip = request.client.host if request.client else "unknown"
    allowed, retry = rate_limiter.allow(f"auth:{ip}", settings.auth_rate_limit_per_minute, 60)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many authentication attempts. Retry in {retry}s.",
        )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    _check_auth_rate_limit(request)
    return register_user(
        db,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
        organization=payload.organization,
        job_title=payload.job_title,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    _check_auth_rate_limit(request)
    return authenticate_user(db, email=payload.email, password=payload.password)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshTokenRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return refresh_user_tokens(db, refresh_token=payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MessageResponse:
    logout_user(db, user)
    return MessageResponse(message="Logged out successfully. Active tokens revoked.")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return user_to_out(db, user)


@router.patch("/me", response_model=UserOut)
def update_profile(
    payload: UserProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    for field in ("full_name", "organization", "job_title", "adaptive_difficulty_enabled", "hints_enabled", "preferred_theme"):
        val = getattr(payload, field)
        if val is not None:
            setattr(user, field, val.strip() if isinstance(val, str) else val)
    log_audit(db, user_id=user.id, action="profile.update", resource_type="user", resource_id=user.id)
    db.commit()
    db.refresh(user)
    return user_to_out(db, user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: PasswordChangeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    user.token_version += 1
    log_audit(db, user_id=user.id, action="auth.password_changed", resource_type="user", resource_id=user.id)
    db.commit()
    return MessageResponse(message="Password updated. Please sign in again.")


@router.delete("/me", response_model=MessageResponse)
def delete_my_account(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    log_audit(db, user_id=None, action="user.self_deleted", resource_type="user", resource_id=user.id)
    db.delete(user)
    db.commit()
    return MessageResponse(message="Account and associated simulation data deleted.")
