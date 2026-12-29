"""Agent 4: Environment Simulation Agent — maintains world state and generates events."""

from __future__ import annotations

import time
from typing import Any

from app.prompts.templates import ENV_SIM_SYSTEM
from app.schemas.agents import (
    AgentExecutionRecord,
    DecisionAnalysisOutput,
    EnvironmentEventItem,
    EnvironmentUpdateOutput,
)
from app.services.llm_service import GeminiLLMService
from app.tools.simulation_tools import tool_update_environment


def run_environment_simulation_agent(
    *,
    llm: GeminiLLMService,
    category_slug: str,
    current_env: dict[str, Any],
    decision: DecisionAnalysisOutput,
    turn_number: int,
    difficulty: str,
) -> tuple[EnvironmentUpdateOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> EnvironmentUpdateOutput:
        delta: dict[str, Any] = {}
        events: list[EnvironmentEventItem] = []
        pressure = {"Beginner": 2, "Intermediate": 5, "Advanced": 8, "Expert": 11}.get(difficulty, 5)

        if decision.quality_tier == "strong":
            shift = 12
            trend = "improving"
            summary = f"Turn {turn_number}: Stabilizing actions improved operational metrics and lowered escalation risk."
            events.append(
                EnvironmentEventItem(
                    event_type="progress",
                    severity="positive",
                    title="Coordinated Progress Recorded",
                    description="Key stakeholders acknowledged your structured response and updated status indicators accordingly.",
                    state_delta={"tier": "strong"},
                )
            )
        elif decision.quality_tier == "weak":
            shift = -10 - (pressure // 2)
            trend = "worsening"
            summary = f"Turn {turn_number}: Gaps or risky choices elevated operational pressure across active systems."
            events.append(
                EnvironmentEventItem(
                    event_type="escalation",
                    severity="critical",
                    title="Risk Escalation Detected",
                    description="Unresolved concerns triggered a secondary alert. Re-prioritize core safeguards on the next turn.",
                    state_delta={"tier": "weak"},
                )
            )
        else:
            shift = 2
            trend = "stable"
            summary = f"Turn {turn_number}: Partial progress achieved; monitoring indicators remain active."
            if turn_number % 2 == 0:
                events.append(
                    EnvironmentEventItem(
                        event_type="twist",
                        severity="warning",
                        title="New Stakeholder Inquiry",
                        description="Leadership requested a brief status summary with confirmed facts and next checkpoint timing.",
                        state_delta={"pressure": pressure},
                    )
                )

        for key, val in current_env.items():
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                continue
            if key in {"threat_level", "risk_index"}:
                delta[key] = max(0, min(100, val - shift))
            elif key in {
                "containment_level",
                "evidence_integrity",
                "system_stability",
                "stakeholder_trust",
                "customer_satisfaction",
                "service_availability",
                "team_alignment",
                "budget_health",
                "readiness_score",
            }:
                delta[key] = max(0, min(100, val + shift))

        updated_env = dict(current_env)
        updated_env.update(delta)
        updated_env["last_turn_updated"] = turn_number
        updated_env["difficulty_pressure"] = difficulty
        return EnvironmentUpdateOutput(
            updated_variables=updated_env,
            summary=summary,
            new_events=events,
            risk_trend=trend,  # type: ignore[arg-type]
        )

    prompt = (
        f"Category: {category_slug}, Turn: {turn_number}, Difficulty: {difficulty}\n"
        f"Current Env: {current_env}\nDecision Analysis: {decision.model_dump_json()}"
    )
    res = llm.generate_structured(
        system_instruction=ENV_SIM_SYSTEM,
        prompt=prompt,
        schema=EnvironmentUpdateOutput,
        demo_factory=_demo,
    )
    output: EnvironmentUpdateOutput = res.parsed  # type: ignore[assignment]
    guarded_env, env_tool_rec = tool_update_environment(current_env, output.updated_variables)
    output.updated_variables = guarded_env
    record = AgentExecutionRecord(
        agent_name="Environment Simulation Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        tool_calls=[env_tool_rec],
        summary=output.summary,
    )
    return output, record
