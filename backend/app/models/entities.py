"""SQLAlchemy ORM models covering all 23 SimuVerse AI tables.

Portable across PostgreSQL 15+ (production / Docker) and SQLite 3 (local dev / tests).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


# ---------------------------------------------------------------------------
# 1. users, 2. roles, 3. user_roles
# ---------------------------------------------------------------------------


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    organization: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    job_title: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    adaptive_difficulty_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hints_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preferred_theme: Mapped[str] = mapped_column(String(16), default="dark", nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user_roles: Mapped[list[UserRole]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    scenarios: Mapped[list[Scenario]] = relationship(
        back_populates="creator", cascade="all, delete-orphan"
    )
    sessions: Mapped[list[SimulationSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Role(TimestampMixin, Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    user_roles: Mapped[list[UserRole]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )


class UserRole(TimestampMixin, Base):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_role"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("roles.id", ondelete="CASCADE"), index=True, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="user_roles")
    role: Mapped[Role] = relationship(back_populates="user_roles")


# ---------------------------------------------------------------------------
# 4. simulation_categories, 5. scenario_templates
# ---------------------------------------------------------------------------


class SimulationCategory(TimestampMixin, Base):
    __tablename__ = "simulation_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    icon_name: Mapped[str] = mapped_column(String(60), default="Shield", nullable=False)
    default_difficulty: Mapped[str] = mapped_column(String(30), default="Intermediate", nullable=False)
    safety_disclaimer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    templates: Mapped[list[ScenarioTemplate]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )
    scenarios: Mapped[list[Scenario]] = relationship(back_populates="category")


class ScenarioTemplate(TimestampMixin, Base):
    __tablename__ = "scenario_templates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_categories.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    industry: Mapped[str] = mapped_column(String(120), default="Enterprise Technology", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="Intermediate", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    max_turns: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    default_characters: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    initial_environment: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    constraints: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    category: Mapped[SimulationCategory] = relationship(back_populates="templates")


# ---------------------------------------------------------------------------
# 6. scenarios, 7. scenario_characters
# ---------------------------------------------------------------------------


class Scenario(TimestampMixin, Base):
    __tablename__ = "scenarios"
    __table_args__ = (Index("ix_scenarios_cat_diff", "category_id", "difficulty"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_categories.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    creator_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    template_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("scenario_templates.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    industry: Mapped[str] = mapped_column(String(120), default="Technology", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="Intermediate", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    max_turns: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    constraints: Mapped[str] = mapped_column(Text, default="", nullable=False)
    initial_environment: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    success_conditions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    failure_conditions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    branching_blueprint: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    evaluation_criteria: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(20), default="demo", nullable=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="approved", nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    validation_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    safety_disclaimer: Mapped[str] = mapped_column(Text, default="", nullable=False)

    category: Mapped[SimulationCategory] = relationship(back_populates="scenarios")
    creator: Mapped[User | None] = relationship(back_populates="scenarios")
    characters: Mapped[list[ScenarioCharacter]] = relationship(
        back_populates="scenario", cascade="all, delete-orphan"
    )
    sessions: Mapped[list[SimulationSession]] = relationship(
        back_populates="scenario", cascade="all, delete-orphan"
    )


class ScenarioCharacter(TimestampMixin, Base):
    __tablename__ = "scenario_characters"
    __table_args__ = (UniqueConstraint("scenario_id", "character_key", name="uq_scenario_char_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scenario_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scenarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    character_key: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(120), nullable=False)
    personality: Mapped[str] = mapped_column(Text, default="", nullable=False)
    knowledge_scope: Mapped[str] = mapped_column(Text, default="", nullable=False)
    emotional_state: Mapped[str] = mapped_column(String(80), default="composed", nullable=False)
    objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    communication_style: Mapped[str] = mapped_column(String(120), default="professional", nullable=False)
    relationship_to_learner: Mapped[str] = mapped_column(String(120), default="colleague", nullable=False)
    avatar_color: Mapped[str] = mapped_column(String(24), default="#3B82F6", nullable=False)

    scenario: Mapped[Scenario] = relationship(back_populates="characters")


# ---------------------------------------------------------------------------
# 8. simulation_sessions, 9. simulation_messages, 10. user_decisions
# ---------------------------------------------------------------------------


class SimulationSession(TimestampMixin, Base):
    __tablename__ = "simulation_sessions"
    __table_args__ = (Index("ix_sessions_user_status", "user_id", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scenario_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scenarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), default="active", index=True, nullable=False)
    current_difficulty: Mapped[str] = mapped_column(String(30), default="Intermediate", nullable=False)
    adaptive_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    current_turn: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_turns: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    completed_objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    character_states: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    active_branch: Mapped[str] = mapped_column(String(80), default="baseline", nullable=False)
    outcome_status: Mapped[str] = mapped_column(String(40), default="in_progress", nullable=False)
    latest_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_action_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    generation_mode: Mapped[str] = mapped_column(String(20), default="demo", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="sessions")
    scenario: Mapped[Scenario] = relationship(back_populates="sessions")
    messages: Mapped[list[SimulationMessage]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="SimulationMessage.created_at"
    )
    decisions: Mapped[list[UserDecision]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="UserDecision.turn_number"
    )
    environment_states: Mapped[list[EnvironmentState]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="EnvironmentState.turn_number"
    )
    events: Mapped[list[ScenarioEvent]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ScenarioEvent.created_at"
    )
    outcomes: Mapped[list[SimulationOutcome]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class SimulationMessage(TimestampMixin, Base):
    __tablename__ = "simulation_messages"
    __table_args__ = (Index("ix_messages_session_turn", "session_id", "turn_number"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sender_type: Mapped[str] = mapped_column(String(30), nullable=False)  # learner | character | narrator | system
    character_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sender_name: Mapped[str] = mapped_column(String(120), nullable=False)
    sender_role: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    emotional_tone: Mapped[str] = mapped_column(String(60), default="neutral", nullable=False)
    suggested_actions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    session: Mapped[SimulationSession] = relationship(back_populates="messages")


class UserDecision(TimestampMixin, Base):
    __tablename__ = "user_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    action_text: Mapped[str] = mapped_column(Text, nullable=False)
    target_character_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detected_intent: Mapped[str] = mapped_column(String(120), default="general_response", nullable=False)
    risk_level: Mapped[str] = mapped_column(String(30), default="low", nullable=False)
    objective_alignment: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    contradictions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    consequences_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    branch_transition: Mapped[str] = mapped_column(String(80), default="baseline", nullable=False)
    turn_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    analysis_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    session: Mapped[SimulationSession] = relationship(back_populates="decisions")


# ---------------------------------------------------------------------------
# 11. environment_states, 12. scenario_events, 13. simulation_outcomes
# ---------------------------------------------------------------------------


class EnvironmentState(TimestampMixin, Base):
    __tablename__ = "environment_states"
    __table_args__ = (UniqueConstraint("session_id", "turn_number", name="uq_env_session_turn"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    variables: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)

    session: Mapped[SimulationSession] = relationship(back_populates="environment_states")


class ScenarioEvent(TimestampMixin, Base):
    __tablename__ = "scenario_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), default="alert", nullable=False)
    severity: Mapped[str] = mapped_column(String(30), default="info", nullable=False)  # info | warning | critical | positive
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    state_delta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    session: Mapped[SimulationSession] = relationship(back_populates="events")


class SimulationOutcome(TimestampMixin, Base):
    __tablename__ = "simulation_outcomes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    branch_name: Mapped[str] = mapped_column(String(80), nullable=False)
    outcome_type: Mapped[str] = mapped_column(String(40), default="intermediate", nullable=False)  # intermediate | final
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    impact_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_recovery_opportunity: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    session: Mapped[SimulationSession] = relationship(back_populates="outcomes")


# ---------------------------------------------------------------------------
# 14. evaluation_rubrics, 15. performance_evaluations, 16. difficulty_history
# ---------------------------------------------------------------------------


class EvaluationRubric(TimestampMixin, Base):
    __tablename__ = "evaluation_rubrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    category_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("simulation_categories.id", ondelete="CASCADE"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    criteria: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class PerformanceEvaluation(TimestampMixin, Base):
    __tablename__ = "performance_evaluations"
    __table_args__ = (Index("ix_eval_session_turn", "session_id", "turn_number"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rubric_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("evaluation_rubrics.id", ondelete="SET NULL"), nullable=True
    )
    turn_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    dimension_scores: Mapped[dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    dimension_weights: Mapped[dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    strengths: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    evidence_references: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    is_final: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class DifficultyHistory(TimestampMixin, Base):
    __tablename__ = "difficulty_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_difficulty: Mapped[str] = mapped_column(String(30), nullable=False)
    new_difficulty: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    rolling_score: Mapped[float] = mapped_column(Float, nullable=False)
    hint_triggered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


# ---------------------------------------------------------------------------
# 17. agent_execution_logs, 18. agent_checkpoints, 19. agent_memory
# ---------------------------------------------------------------------------


class AgentExecutionLog(TimestampMixin, Base):
    __tablename__ = "agent_execution_logs"
    __table_args__ = (Index("ix_agent_logs_session_wf", "session_id", "workflow_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=True
    )
    scenario_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("scenarios.id", ondelete="SET NULL"), index=True, nullable=True
    )
    workflow_name: Mapped[str] = mapped_column(String(80), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    turn_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="completed", nullable=False)  # running|completed|failed|retried
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    validation_passed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    tokens_input: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tokens_output: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tool_calls: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sanitized_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    generation_mode: Mapped[str] = mapped_column(String(20), default="demo", nullable=False)


class AgentCheckpoint(TimestampMixin, Base):
    __tablename__ = "agent_checkpoints"
    __table_args__ = (UniqueConstraint("session_id", "turn_number", name="uq_checkpoint_session_turn"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    workflow_name: Mapped[str] = mapped_column(String(80), nullable=False)
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    state_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AgentMemory(TimestampMixin, Base):
    __tablename__ = "agent_memory"
    __table_args__ = (Index("ix_memory_user_session", "user_id", "session_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), index=True, nullable=True
    )
    memory_type: Mapped[str] = mapped_column(String(40), default="interaction", nullable=False)  # interaction|character|preference|performance
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    importance: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)


# ---------------------------------------------------------------------------
# 20. training_assignments, 21. feedback_reports, 22. audit_logs, 23. application_settings
# ---------------------------------------------------------------------------


class TrainingAssignment(TimestampMixin, Base):
    __tablename__ = "training_assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scenario_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scenarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assigned_to_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assigned_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    rubric_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("evaluation_rubrics.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(30), default="assigned", nullable=False)  # assigned|in_progress|completed
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class FeedbackReport(TimestampMixin, Base):
    __tablename__ = "feedback_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    good_decisions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    poor_decisions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    alternative_approaches: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    missed_opportunities: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    improvement_plan: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_simulations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    report_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    disclaimer: Mapped[str] = mapped_column(
        Text,
        default="AI-generated educational feedback only. Scores are not professionally validated certifications or automated hiring decisions.",
        nullable=False,
    )


class AuditLog(TimestampMixin, Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class ApplicationSetting(TimestampMixin, Base):
    __tablename__ = "application_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    value_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
