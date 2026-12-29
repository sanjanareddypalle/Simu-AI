"""Workflow A: LangGraph Scenario Generation with Critic-Reviser conditional loop."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.character_generation import run_character_generation_agent
from app.agents.critic_validation import run_critic_for_scenario
from app.agents.scenario_planning import run_scenario_planning_agent
from app.agents.supervisor import run_supervisor_agent
from app.core.config import get_settings
from app.services.llm_service import GeminiLLMService


class ScenarioGenerationState(TypedDict, total=False):
    request_data: dict[str, Any]
    category_slug: str
    supervisor_plan: dict[str, Any]
    scenario_plan: dict[str, Any]
    characters: list[dict[str, Any]]
    environment: dict[str, Any]
    validation_result: dict[str, Any]
    revision_feedback: str
    retry_count: int
    max_retries: int
    agent_executions: list[dict[str, Any]]
    tokens_total: int
    generation_mode: str


def build_scenario_workflow(llm: GeminiLLMService, db: Session | None = None):
    """Compile the LangGraph StateGraph for autonomous scenario generation."""

    def supervisor_node(state: ScenarioGenerationState) -> dict[str, Any]:
        req = state["request_data"]
        plan, rec = run_supervisor_agent(
            llm=llm,
            workflow_name="scenario_generation",
            category_slug=req.get("category_slug", "cybersecurity-incident-response"),
            goal_text=req.get("title") or req.get("context") or "Generate adaptive simulation scenario",
            difficulty=req.get("difficulty", "Intermediate"),
            max_turns=int(req.get("max_turns", 8)),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "supervisor_plan": plan.model_dump(),
            "category_slug": req.get("category_slug", "cybersecurity-incident-response"),
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def planning_node(state: ScenarioGenerationState) -> dict[str, Any]:
        plan, rec = run_scenario_planning_agent(
            llm=llm,
            db=db,
            request_data=state["request_data"],
            revision_feedback=state.get("revision_feedback", ""),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "scenario_plan": plan.model_dump(),
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def character_node(state: ScenarioGenerationState) -> dict[str, Any]:
        req = state["request_data"]
        plan = state["scenario_plan"]
        chars, rec = run_character_generation_agent(
            llm=llm,
            category_slug=state["category_slug"],
            scenario_title=plan.get("title", "Simulation"),
            num_characters=int(req.get("num_characters", 4)),
            revision_feedback=state.get("revision_feedback", ""),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "characters": [c.model_dump() for c in chars.characters],
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def env_init_node(state: ScenarioGenerationState) -> dict[str, Any]:
        plan = state["scenario_plan"]
        env = dict(plan.get("initial_environment", {}))
        env.setdefault("difficulty_level", plan.get("difficulty", "Intermediate"))
        env["initialized"] = True
        logs = list(state.get("agent_executions", []))
        logs.append(
            {
                "agent_name": "Environment Initialization",
                "workflow_name": "scenario_generation",
                "status": "completed",
                "duration_ms": 1,
                "retry_count": 0,
                "validation_passed": True,
                "tokens_input": 0,
                "tokens_output": 0,
                "tool_calls": [],
                "summary": f"Initialized {len(env)} simulation environment variable(s).",
            }
        )
        return {"environment": env, "agent_executions": logs}

    def critic_node(state: ScenarioGenerationState) -> dict[str, Any]:
        retries = int(state.get("retry_count", 0))
        max_retries = int(state.get("max_retries", 3))
        verdict, rec = run_critic_for_scenario(
            llm=llm,
            scenario_plan=state["scenario_plan"],
            characters=state["characters"],
            retry_count=retries,
            max_retries=max_retries,
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        next_retries = retries if verdict.is_valid else retries + 1
        return {
            "validation_result": verdict.model_dump(),
            "revision_feedback": verdict.revision_instructions,
            "retry_count": next_retries,
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def route_after_critic(state: ScenarioGenerationState) -> str:
        verdict = state.get("validation_result", {})
        if verdict.get("is_valid", True):
            return END
        if int(state.get("retry_count", 0)) > int(state.get("max_retries", 3)):
            return END
        if verdict.get("affected_stage") == "character_generation":
            return "character_generation"
        return "scenario_planning"

    graph = StateGraph(ScenarioGenerationState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("scenario_planning", planning_node)
    graph.add_node("character_generation", character_node)
    graph.add_node("environment_init", env_init_node)
    graph.add_node("critic_validation", critic_node)

    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", "scenario_planning")
    graph.add_edge("scenario_planning", "character_generation")
    graph.add_edge("character_generation", "environment_init")
    graph.add_edge("environment_init", "critic_validation")
    graph.add_conditional_edges(
        "critic_validation",
        route_after_critic,
        {
            "scenario_planning": "scenario_planning",
            "character_generation": "character_generation",
            END: END,
        },
    )
    return graph.compile()


def execute_scenario_generation(
    *,
    llm: GeminiLLMService,
    db: Session | None,
    request_data: dict[str, Any],
) -> ScenarioGenerationState:
    settings = get_settings()
    app = build_scenario_workflow(llm=llm, db=db)
    initial_state: ScenarioGenerationState = {
        "request_data": request_data,
        "category_slug": request_data.get("category_slug", "cybersecurity-incident-response"),
        "revision_feedback": "",
        "retry_count": 0,
        "max_retries": settings.max_agent_retries,
        "agent_executions": [],
        "tokens_total": 0,
        "generation_mode": llm.mode,
    }
    return app.invoke(initial_state)
