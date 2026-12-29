"""Agent 7: Outcome Generation Agent — deterministic branching outcomes and completion rules."""

from __future__ import annotations

import time

from app.prompts.templates import OUTCOME_GEN_SYSTEM
from app.schemas.agents import (
    AgentExecutionRecord,
    DecisionAnalysisOutput,
    EnvironmentUpdateOutput,
    OutcomeGenerationOutput,
)
from app.services.llm_service import GeminiLLMService
from app.tools.simulation_tools import tool_check_completion


def run_outcome_generation_agent(
    *,
    llm: GeminiLLMService,
    decision: DecisionAnalysisOutput,
    env_update: EnvironmentUpdateOutput,
    all_objectives: list[str],
    completed_objectives: list[str],
    current_turn: int,
    max_turns: int,
    active_branch: str,
) -> tuple[OutcomeGenerationOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> OutcomeGenerationOutput:
        merged_done = list(completed_objectives)
        new_done: list[str] = []
        for obj in decision.aligned_objectives:
            if obj in all_objectives and obj not in merged_done:
                new_done.append(obj)
                merged_done.append(obj)

        env_vars = env_update.updated_variables
        stability_vals = [
            float(env_vars[k])
            for k in ("containment_level", "system_stability", "stakeholder_trust", "customer_satisfaction", "service_availability", "readiness_score", "budget_health")
            if k in env_vars and isinstance(env_vars[k], (int, float))
        ]
        avg_health = sum(stability_vals) / len(stability_vals) if stability_vals else 60.0

        if decision.quality_tier == "strong" and avg_health >= 68:
            branch = "resolved_exemplary" if (len(merged_done) >= max(2, len(all_objectives) - 1) and current_turn >= 3) else "favorable_trajectory"
            title = "Effective Stabilization" if branch != "resolved_exemplary" else "Exemplary Resolution Achieved"
            desc = "Your coordinated actions measurably strengthened operational resilience and kept stakeholders aligned."
            impact = 14.0
            recovery = False
        elif decision.quality_tier == "weak" or avg_health < 35:
            branch = "critical_failure" if avg_health < 22 and current_turn >= 3 else "escalating_disruption"
            title = "Escalated Risk Branch"
            desc = "Pressure increased across the scenario. A decisive, evidence-backed recovery plan on the next turn can still stabilize outcomes."
            impact = -14.0
            recovery = branch != "critical_failure"
        else:
            branch = "partial_containment"
            title = "Partial Containment Branch"
            desc = "Core issues are partially addressed; sharper prioritization and stakeholder updates will unlock an exemplary resolution."
            impact = 4.0
            recovery = True

        done, reason = tool_check_completion(
            current_turn=current_turn,
            max_turns=max_turns,
            completed_objectives=merged_done,
            all_objectives=all_objectives,
            branch_name=branch,
        )[0]

        return OutcomeGenerationOutput(
            branch_name=branch,
            outcome_title=title,
            outcome_description=desc,
            outcome_type="final" if done else "intermediate",
            impact_score=impact,
            completed_objectives_delta=new_done,
            is_recovery_opportunity=recovery,
            scenario_completed=done,
            completion_reason=reason,
        )

    prompt = (
        f"Current branch: {active_branch}, Turn: {current_turn}/{max_turns}\n"
        f"Decision: {decision.model_dump_json()}\nEnv: {env_update.summary}\n"
        f"Completed objectives: {len(completed_objectives)}/{len(all_objectives)}"
    )
    res = llm.generate_structured(
        system_instruction=OUTCOME_GEN_SYSTEM,
        prompt=prompt,
        schema=OutcomeGenerationOutput,
        demo_factory=_demo,
    )
    output: OutcomeGenerationOutput = res.parsed  # type: ignore[assignment]

    # Deterministic completion guard — LLM cannot prematurely corrupt turn limit logic
    merged_obj = list(dict.fromkeys(completed_objectives + output.completed_objectives_delta))
    det_done, det_reason = tool_check_completion(
        current_turn=current_turn,
        max_turns=max_turns,
        completed_objectives=merged_obj,
        all_objectives=all_objectives,
        branch_name=output.branch_name,
    )
    output.scenario_completed = det_done[0]
    output.completion_reason = det_done[1]
    if output.scenario_completed:
        output.outcome_type = "final"

    record = AgentExecutionRecord(
        agent_name="Outcome Generation Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        tool_calls=[det_reason],
        summary=f"Branch='{output.branch_name}', completed={output.scenario_completed}, +{len(output.completed_objectives_delta)} objective(s).",
    )
    return output, record
