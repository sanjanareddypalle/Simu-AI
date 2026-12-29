"""Evaluation, feedback report, and analytics schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RubricCreateRequest(BaseModel):
    category_id: str | None = None
    name: str = Field(min_length=3, max_length=150)
    description: str = ""
    criteria: list[dict[str, Any]] = Field(min_length=1)


class RubricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str | None
    name: str
    description: str
    criteria: list[dict[str, Any]]
    is_default: bool
    created_at: datetime


class EvaluationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    turn_number: int
    overall_score: float
    dimension_scores: dict[str, float]
    dimension_weights: dict[str, float]
    strengths: list[str]
    weaknesses: list[str]
    evidence_references: list[dict[str, Any]]
    is_final: bool
    created_at: datetime


class FeedbackReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    overall_score: float
    executive_summary: str
    good_decisions: list[str]
    poor_decisions: list[str]
    alternative_approaches: list[str]
    missed_opportunities: list[str]
    improvement_plan: list[str]
    recommended_simulations: list[str]
    report_payload: dict[str, Any]
    disclaimer: str
    created_at: datetime


class DashboardAnalyticsOut(BaseModel):
    total_simulations: int
    completed_simulations: int
    active_simulations: int
    average_score: float
    current_competency_level: str
    completion_rate: float
    recent_activity: list[dict[str, Any]]
    recommended_scenarios: list[dict[str, Any]]
    performance_trends: list[dict[str, Any]]
    category_breakdown: list[dict[str, Any]]
    generation_mode: str
