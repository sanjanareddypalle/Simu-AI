"""Trainer and administrator API schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AssignmentCreateRequest(BaseModel):
    scenario_id: str
    assigned_to_user_id: str
    rubric_id: str | None = None
    due_date: datetime | None = None
    notes: str = ""


class ScenarioApprovalRequest(BaseModel):
    approval_status: str = Field(pattern="^(approved|pending_review|rejected)$")
    notes: str = ""


class UserRoleUpdateRequest(BaseModel):
    roles: list[str] = Field(min_length=1)
    is_active: bool | None = None


class CategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = None
    default_difficulty: str | None = Field(default=None, pattern="^(Beginner|Intermediate|Advanced|Expert)$")
    is_active: bool | None = None


class SettingUpdateRequest(BaseModel):
    value_json: dict[str, Any]
    description: str | None = None
    is_public: bool | None = None
