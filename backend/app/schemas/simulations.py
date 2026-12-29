"""Simulation session, messaging, decision, event, and outcome schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SimulationStartRequest(BaseModel):
    scenario_id: str = Field(min_length=1, max_length=64)
    adaptive_enabled: bool = True
    difficulty_override: str | None = Field(
        default=None, pattern="^(Beginner|Intermediate|Advanced|Expert)$"
    )


class SimulationActionRequest(BaseModel):
    action_text: str = Field(min_length=1, max_length=3000)
    target_character_key: str | None = Field(default=None, max_length=64)
    request_hint: bool = False


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    turn_number: int
    sender_type: str
    character_key: str | None
    sender_name: str
    sender_role: str
    content: str
    emotional_tone: str
    suggested_actions: list[str]
    created_at: datetime


class DecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    turn_number: int
    action_text: str
    target_character_key: str | None
    detected_intent: str
    risk_level: str
    objective_alignment: list[str]
    contradictions: list[str]
    consequences_summary: str
    branch_transition: str
    turn_score: float
    created_at: datetime


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    turn_number: int
    event_type: str
    severity: str
    title: str
    description: str
    state_delta: dict[str, Any]
    created_at: datetime


class OutcomeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    turn_number: int
    branch_name: str
    outcome_type: str
    title: str
    description: str
    impact_score: float
    is_recovery_opportunity: bool
    created_at: datetime


class EnvironmentStateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    turn_number: int
    variables: dict[str, Any]
    summary: str
    created_at: datetime


class SimulationSessionOut(BaseModel):
    id: str
    scenario_id: str
    scenario_title: str
    category_slug: str
    category_name: str
    safety_disclaimer: str
    status: str
    current_difficulty: str
    adaptive_enabled: bool
    current_turn: int
    max_turns: int
    learning_objectives: list[str]
    completed_objectives: list[str]
    active_branch: str
    outcome_status: str
    latest_score: float | None
    total_tokens_used: int
    last_hint: str | None
    generation_mode: str
    characters: list[dict[str, Any]]
    environment: dict[str, Any]
    environment_summary: str
    messages: list[MessageOut]
    events: list[EventOut]
    decisions: list[DecisionOut]
    outcomes: list[OutcomeOut]
    started_at: datetime
    paused_at: datetime | None
    completed_at: datetime | None


class SimulationActionResponse(BaseModel):
    session_id: str
    turn_number: int
    status: str
    current_difficulty: str
    active_branch: str
    outcome_status: str
    latest_score: float | None
    completed_objectives: list[str]
    new_messages: list[MessageOut]
    new_events: list[EventOut]
    environment: dict[str, Any]
    environment_summary: str
    difficulty_change: dict[str, Any] | None = None
    last_hint: str | None = None
    completed: bool = False
    agent_executions: list[dict[str, Any]] = Field(default_factory=list)
    generation_mode: str = "demo"
