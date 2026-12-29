"""Strict Pydantic schemas for all 12 autonomous agents and LangGraph workflow state."""

from typing import Any, Literal

from pydantic import BaseModel, Field

DifficultyLevel = Literal["Beginner", "Intermediate", "Advanced", "Expert"]
RiskLevel = Literal["low", "medium", "high", "critical"]


class AgentToolCallRecord(BaseModel):
    tool_name: str
    arguments_summary: str
    result_summary: str
    authorized: bool = True


class AgentExecutionRecord(BaseModel):
    agent_name: str
    workflow_name: str
    status: Literal["completed", "retried", "failed"] = "completed"
    duration_ms: int = 0
    retry_count: int = 0
    validation_passed: bool = True
    tokens_input: int = 0
    tokens_output: int = 0
    tool_calls: list[AgentToolCallRecord] = Field(default_factory=list)
    summary: str = ""
    sanitized_error: str | None = None


class SupervisorPlanOutput(BaseModel):
    interpreted_goal: str
    domain_focus: str
    selected_agents: list[str] = Field(min_length=1)
    target_difficulty: DifficultyLevel = "Intermediate"
    recommended_max_turns: int = Field(default=8, ge=3, le=20)
    safety_notes: list[str] = Field(default_factory=list)
    should_end: bool = False
    end_reason: str = ""


class BranchSpec(BaseModel):
    branch_id: str
    label: str
    trigger_condition: str
    narrative_summary: str
    outcome_type: Literal["exemplary", "partial", "escalated", "recovery"]


class ScenarioPlanOutput(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    subtitle: str = Field(default="", max_length=300)
    description: str = Field(min_length=20)
    industry: str = "Enterprise Technology"
    difficulty: DifficultyLevel = "Intermediate"
    estimated_minutes: int = Field(default=20, ge=5, le=120)
    max_turns: int = Field(default=8, ge=3, le=20)
    learning_objectives: list[str] = Field(min_length=2)
    constraints: str = ""
    initial_environment: dict[str, Any] = Field(default_factory=dict)
    success_conditions: list[str] = Field(min_length=1)
    failure_conditions: list[str] = Field(min_length=1)
    branching_blueprint: list[BranchSpec] = Field(min_length=3)
    evaluation_criteria: dict[str, float] = Field(default_factory=dict)
    opening_narrative: str = ""


class CharacterProfile(BaseModel):
    character_key: str
    name: str
    role: str
    personality: str
    knowledge_scope: str
    emotional_state: str = "composed"
    objectives: list[str] = Field(default_factory=list)
    communication_style: str = "professional and clear"
    relationship_to_learner: str = "colleague"
    avatar_color: str = "#3B82F6"


class CharacterGenerationOutput(BaseModel):
    characters: list[CharacterProfile] = Field(min_length=2, max_length=6)


class EnvironmentEventItem(BaseModel):
    event_type: str = "update"
    severity: Literal["info", "warning", "critical", "positive"] = "info"
    title: str
    description: str
    state_delta: dict[str, Any] = Field(default_factory=dict)


class EnvironmentUpdateOutput(BaseModel):
    updated_variables: dict[str, Any] = Field(default_factory=dict)
    summary: str
    new_events: list[EnvironmentEventItem] = Field(default_factory=list)
    risk_trend: Literal["improving", "stable", "worsening"] = "stable"


class CharacterMessageItem(BaseModel):
    character_key: str
    sender_name: str
    sender_role: str
    content: str
    emotional_tone: str = "focused"
    updated_emotional_state: str = "focused"


class CharacterInteractionOutput(BaseModel):
    messages: list[CharacterMessageItem] = Field(min_length=1, max_length=3)
    suggested_actions: list[str] = Field(default_factory=list)
    narrator_note: str = ""


class DecisionAnalysisOutput(BaseModel):
    detected_intent: str
    key_actions: list[str] = Field(default_factory=list)
    risk_level: RiskLevel = "low"
    potential_consequences: list[str] = Field(default_factory=list)
    aligned_objectives: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    policy_adherence_score: float = Field(ge=0.0, le=100.0)
    evidence_excerpt: str = ""
    quality_tier: Literal["strong", "moderate", "weak"] = "moderate"
    prompt_injection_detected: bool = False


class OutcomeGenerationOutput(BaseModel):
    branch_name: str
    outcome_title: str
    outcome_description: str
    outcome_type: Literal["intermediate", "final"] = "intermediate"
    impact_score: float = Field(ge=-50.0, le=50.0, default=0.0)
    completed_objectives_delta: list[str] = Field(default_factory=list)
    is_recovery_opportunity: bool = False
    scenario_completed: bool = False
    completion_reason: str = ""


class EvidenceReference(BaseModel):
    turn_number: int
    source: str
    excerpt: str
    dimension: str
    impact: Literal["positive", "neutral", "negative"] = "neutral"


class PerformanceEvaluationOutput(BaseModel):
    dimension_scores: dict[str, float]
    dimension_weights: dict[str, float]
    overall_score: float = Field(ge=0.0, le=100.0)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    rationale: str = ""


class AdaptiveDifficultyOutput(BaseModel):
    previous_difficulty: DifficultyLevel
    new_difficulty: DifficultyLevel
    changed: bool = False
    reason: str
    rolling_score: float = Field(ge=0.0, le=100.0)
    observations_considered: int = 0
    hint_triggered: bool = False
    optional_hint: str | None = None


class CriticValidationOutput(BaseModel):
    is_valid: bool = True
    checks_passed: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    revision_instructions: str = ""
    affected_stage: str = ""
    safety_passed: bool = True
    fairness_passed: bool = True


class MemoryRetrievalOutput(BaseModel):
    retrieved_items: list[dict[str, Any]] = Field(default_factory=list)
    summary: str = ""


class FeedbackReportOutput(BaseModel):
    executive_summary: str
    good_decisions: list[str] = Field(default_factory=list)
    poor_decisions: list[str] = Field(default_factory=list)
    alternative_approaches: list[str] = Field(default_factory=list)
    missed_opportunities: list[str] = Field(default_factory=list)
    improvement_plan: list[str] = Field(default_factory=list)
    recommended_simulations: list[str] = Field(default_factory=list)
