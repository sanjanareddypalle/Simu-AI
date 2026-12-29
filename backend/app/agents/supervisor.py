"""Agent 1: Supervisor Agent — interprets goals, selects agents, monitors progress."""

from __future__ import annotations

import time

from app.prompts.templates import SUPERVISOR_SYSTEM
from app.schemas.agents import AgentExecutionRecord, SupervisorPlanOutput
from app.services.llm_service import GeminiLLMService


def run_supervisor_agent(
    *,
    llm: GeminiLLMService,
    workflow_name: str,
    category_slug: str,
    goal_text: str,
    difficulty: str,
    max_turns: int,
    current_turn: int = 0,
    safety_notes: list[str] | None = None,
) -> tuple[SupervisorPlanOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> SupervisorPlanOutput:
        agents = (
            ["scenario_planning", "character_generation", "environment_init", "critic_validation"]
            if workflow_name == "scenario_generation"
            else [
                "memory",
                "decision_analysis",
                "environment_simulation",
                "character_interaction",
                "outcome_generation",
                "performance_evaluation",
                "adaptive_difficulty",
                "critic_validation",
            ]
        )
        return SupervisorPlanOutput(
            interpreted_goal=goal_text[:240] or f"Run {category_slug} adaptive simulation",
            domain_focus=category_slug.replace("-", " ").title(),
            selected_agents=agents,
            target_difficulty=difficulty,  # type: ignore[arg-type]
            recommended_max_turns=max(3, min(20, max_turns)),
            safety_notes=safety_notes or ["Fictional educational simulation only."],
            should_end=(current_turn >= max_turns and workflow_name == "interactive_simulation"),
            end_reason="Turn limit reached." if current_turn >= max_turns else "",
        )

    prompt = (
        f"Workflow: {workflow_name}\nCategory: {category_slug}\nDifficulty: {difficulty}\n"
        f"Max turns: {max_turns}, Current turn: {current_turn}\nGoal: {goal_text}"
    )
    res = llm.generate_structured(
        system_instruction=SUPERVISOR_SYSTEM,
        prompt=prompt,
        schema=SupervisorPlanOutput,
        demo_factory=_demo,
    )
    output: SupervisorPlanOutput = res.parsed  # type: ignore[assignment]
    record = AgentExecutionRecord(
        agent_name="Supervisor Agent",
        workflow_name=workflow_name,
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Coordinated {len(output.selected_agents)} agent(s) for {output.domain_focus} at {output.target_difficulty} difficulty.",
    )
    return output, record
