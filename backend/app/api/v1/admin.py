"""Administrator portal endpoints (/api/v1/admin) — RBAC: admin only."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.entities import (
    AgentExecutionLog,
    ApplicationSetting,
    AuditLog,
    Scenario,
    SimulationCategory,
    SimulationSession,
    User,
    UserRole,
)
from app.schemas.admin import CategoryUpdateRequest, SettingUpdateRequest, UserRoleUpdateRequest
from app.services.auth_service import ensure_role, get_user_roles, log_audit, require_roles

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/overview", response_model=dict[str, Any])
def admin_overview(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    total_tokens = db.query(func.coalesce(func.sum(AgentExecutionLog.tokens_input + AgentExecutionLog.tokens_output), 0)).scalar() or 0
    return {
        "system_health": "healthy",
        "database_backend": "sqlite" if settings.is_sqlite else "postgresql",
        "llm_mode": settings.llm_mode,
        "gemini_model": settings.gemini_model or "deterministic-demo-engine",
        "total_users": db.query(User).count(),
        "total_scenarios": db.query(Scenario).count(),
        "total_sessions": db.query(SimulationSession).count(),
        "total_agent_executions": db.query(AgentExecutionLog).count(),
        "total_tokens_used": int(total_tokens),
        "moderation_events": db.query(AuditLog).filter(AuditLog.severity.in_(["warning", "critical"])).count(),
    }


@router.get("/users", response_model=list[dict[str, Any]])
def list_users(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "organization": u.organization,
            "is_active": u.is_active,
            "roles": get_user_roles(db, u),
            "created_at": u.created_at.isoformat(),
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/roles", response_model=dict[str, Any])
def update_user_roles(
    user_id: str,
    payload: UserRoleUpdateRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise NotFoundError("User not found.")
    db.query(UserRole).filter(UserRole.user_id == target.id).delete()
    for role_name in sorted(set(payload.roles)):
        if role_name not in {"learner", "trainer", "admin"}:
            continue
        role = ensure_role(db, role_name)
        db.add(UserRole(user_id=target.id, role_id=role.id))
    if payload.is_active is not None:
        target.is_active = payload.is_active
        if not payload.is_active:
            target.token_version += 1
    log_audit(db, user_id=admin.id, action="admin.user_roles_updated", resource_type="user", resource_id=target.id, details={"roles": payload.roles, "is_active": target.is_active})
    db.commit()
    return {"id": target.id, "roles": get_user_roles(db, target), "is_active": target.is_active}


@router.patch("/categories/{category_id}", response_model=dict[str, Any])
def update_category(
    category_id: str,
    payload: CategoryUpdateRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    cat = db.query(SimulationCategory).filter(SimulationCategory.id == category_id).first()
    if cat is None:
        raise NotFoundError("Category not found.")
    for field in ("name", "description", "default_difficulty", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            setattr(cat, field, val)
    log_audit(db, user_id=admin.id, action="admin.category_updated", resource_type="category", resource_id=cat.id)
    db.commit()
    return {"id": cat.id, "name": cat.name, "is_active": cat.is_active, "default_difficulty": cat.default_difficulty}


@router.get("/logs", response_model=list[dict[str, Any]])
def get_audit_logs(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "severity": log.severity,
            "details": log.details,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/settings", response_model=list[dict[str, Any]])
def list_settings(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.query(ApplicationSetting).order_by(ApplicationSetting.key.asc()).all()
    return [
        {"key": r.key, "value_json": r.value_json, "description": r.description, "is_public": r.is_public}
        for r in rows
    ]


@router.put("/settings/{key}", response_model=dict[str, Any])
def upsert_setting(
    key: str,
    payload: SettingUpdateRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == key).first()
    if row is None:
        row = ApplicationSetting(key=key, value_json=payload.value_json, description=payload.description or "", is_public=bool(payload.is_public))
        db.add(row)
    else:
        row.value_json = payload.value_json
        if payload.description is not None:
            row.description = payload.description
        if payload.is_public is not None:
            row.is_public = payload.is_public
    log_audit(db, user_id=admin.id, action="admin.setting_updated", resource_type="setting", resource_id=key)
    db.commit()
    return {"key": row.key, "value_json": row.value_json, "description": row.description}
