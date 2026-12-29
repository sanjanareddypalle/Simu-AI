"""Scenario categories, templates, generation, and character schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    icon_name: str
    default_difficulty: str
    safety_disclaimer: str
    is_active: bool
    sort_order: int
    scenario_count: int = 0


class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str
    title: str
    summary: str
    industry: str
    difficulty: str
    estimated_minutes: int
    max_turns: int
    learning_objectives: list[str]
    default_characters: list[dict[str, Any]]
    initial_environment: dict[str, Any]
    constraints: str
    is_featured: bool


class CharacterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    character_key: str
    name: str
    role: str
    personality: str
    knowledge_scope: str
    emotional_state: str
    objectives: list[str]
    communication_style: str
    relationship_to_learner: str
    avatar_color: str


class ScenarioGenerateRequest(BaseModel):
    category_slug: str = Field(min_length=2, max_length=80)
    title: str | None = Field(default=None, max_length=200)
    industry: str = Field(default="Enterprise Technology", min_length=2, max_length=120)
    difficulty: str = Field(default="Intermediate", pattern="^(Beginner|Intermediate|Advanced|Expert)$")
    learning_objectives: list[str] = Field(default_factory=list, max_length=10)
    num_characters: int = Field(default=4, ge=2, le=6)
    estimated_minutes: int = Field(default=20, ge=5, le=120)
    max_turns: int = Field(default=8, ge=3, le=20)
    evaluation_criteria: dict[str, float] | None = None
    context: str = Field(default="", max_length=2500)
    constraints: str = Field(default="", max_length=1500)
    template_id: str | None = None


class ScenarioRegenerateRequest(BaseModel):
    feedback: str = Field(default="Enhance realism and branching depth.", max_length=1500)
    difficulty: str | None = Field(default=None, pattern="^(Beginner|Intermediate|Advanced|Expert)$")


class ScenarioSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str
    category_slug: str = ""
    category_name: str = ""
    title: str
    subtitle: str
    description: str
    industry: str
    difficulty: str
    estimated_minutes: int
    max_turns: int
    learning_objectives: list[str]
    generation_mode: str
    approval_status: str
    is_public: bool
    is_featured: bool
    version: int
    character_count: int = 0
    safety_disclaimer: str = ""
    created_at: datetime


class ScenarioDetailOut(ScenarioSummaryOut):
    constraints: str
    initial_environment: dict[str, Any]
    success_conditions: list[str]
    failure_conditions: list[str]
    branching_blueprint: list[dict[str, Any]]
    validation_summary: dict[str, Any]
    characters: list[CharacterOut]
