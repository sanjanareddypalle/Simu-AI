"""Workflow B: LangGraph Interactive Simulation turn orchestration with critic-reviser loop."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.adaptive_difficulty import run_adaptive_difficulty_agent
from app.agents.character_interaction import run_character_interaction_agent
from app.agents.critic_validation import run_critic_for_turn
from app.agents.decision_analysis import run_decision_analysis_agent
from app.agents.environment_simulation import run_environment_simulation_agent
from app.agents.feedback_report import run_feedback_report_agent
from app.agents.memory import run_memory_retrieve_agent
from app.agents.outcome_generation import run_outcome_generation_agent
from app.agents.performance_evaluation import run_performance_evaluation_agent
from app.core.config import get_settings
from app.schemas.agents import (
    DecisionAnalysisOutput,
    EnvironmentUpdateOutput,
    OutcomeGenerationOutput,
)
from app.services.llm_service import GeminiLLMService


class SimulationTurnState(TypedDict, total=False):
    user_id: str
    session_id: str
    scenario_id: str
    scenario_title: str
    category_slug: str
    learning_objectives: list[str]
    completed_objectives: list[str]
    current_difficulty: str
    adaptive_enabled: bool
    current_turn: int
    max_turns: int
    turns_since_last_difficulty_change: int
    characters: list[dict[str, Any]]
    environment: dict[str, Any]
    active_branch: str
    action_text: str
    target_character_key: str | None
    explicit_hint_requested: bool
    prior_decisions: list[str]
    prior_scores: list[float]
    decision_records: list[dict[str, Any]]
    difficulty_history: list[dict[str, Any]]
    # Produced during workflow
    memory_context: dict[str, Any]
    decision_analysis: dict[str, Any]
    env_update: dict[str, Any]
    character_interaction: dict[str, Any]
    outcome: dict[str, Any]
    evaluation: dict[str, Any]
    difficulty_adjustment: dict[str, Any]
    validation_result: dict[str, Any]
    final_report: dict[str, Any] | None
    scenario_completed: bool
    retry_count: int
    max_retries: int
    agent_executions: list[dict[str, Any]]
    tokens_total: int
    generation_mode: str


def build_simulation_workflow(llm: GeminiLLMService, db: Session | None = None):
    """Compile LangGraph StateGraph for a single validated interactive simulation turn."""

    def memory_node(state: SimulationTurnState) -> dict[str, Any]:
        mem, rec = run_memory_retrieve_agent(
            db=db,
            user_id=state["user_id"],
            session_id=state["session_id"],
            query=state["action_text"],
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {"memory_context": mem.model_dump(), "agent_executions": logs}

    def decision_node(state: SimulationTurnState) -> dict[str, Any]:
        analysis, rec = run_decision_analysis_agent(
            llm=llm,
            category_slug=state["category_slug"],
            action_text=state["action_text"],
            objectives=state.get("learning_objectives", []),
            prior_decisions=state.get("prior_decisions", []),
            turn_number=state["current_turn"],
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "decision_analysis": analysis.model_dump(),
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def environment_node(state: SimulationTurnState) -> dict[str, Any]:
        decision_obj = DecisionAnalysisOutput.model_validate(state["decision_analysis"])
        env_out, rec = run_environment_simulation_agent(
            llm=llm,
            category_slug=state["category_slug"],
            current_env=state.get("environment", {}),
            decision=decision_obj,
            turn_number=state["current_turn"],
            difficulty=state.get("current_difficulty", "Intermediate"),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "env_update": env_out.model_dump(),
            "environment": env_out.updated_variables,
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def character_node(state: SimulationTurnState) -> dict[str, Any]:
        decision_obj = DecisionAnalysisOutput.model_validate(state["decision_analysis"])
        env_obj = EnvironmentUpdateOutput.model_validate(state["env_update"])
        char_out, rec = run_character_interaction_agent(
            llm=llm,
            category_slug=state["category_slug"],
            characters=state.get("characters", []),
            action_text=state["action_text"],
            target_character_key=state.get("target_character_key"),
            decision=decision_obj,
            env_update=env_obj,
            turn_number=state["current_turn"],
            difficulty=state.get("current_difficulty", "Intermediate"),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "character_interaction": char_out.model_dump(),
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def outcome_node(state: SimulationTurnState) -> dict[str, Any]:
        decision_obj = DecisionAnalysisOutput.model_validate(state["decision_analysis"])
        env_obj = EnvironmentUpdateOutput.model_validate(state["env_update"])
        outcome_out, rec = run_outcome_generation_agent(
            llm=llm,
            decision=decision_obj,
            env_update=env_obj,
            all_objectives=state.get("learning_objectives", []),
            completed_objectives=state.get("completed_objectives", []),
            current_turn=state["current_turn"],
            max_turns=state["max_turns"],
            active_branch=state.get("active_branch", "baseline"),
        )
        merged_done = list(
            dict.fromkeys(
                list(state.get("completed_objectives", [])) + outcome_out.completed_objectives_delta
            )
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "outcome": outcome_out.model_dump(),
            "completed_objectives": merged_done,
            "active_branch": outcome_out.branch_name,
            "scenario_completed": outcome_out.scenario_completed,
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def evaluation_node(state: SimulationTurnState) -> dict[str, Any]:
        decision_obj = DecisionAnalysisOutput.model_validate(state["decision_analysis"])
        outcome_obj = OutcomeGenerationOutput.model_validate(state["outcome"])
        eval_out, rec = run_performance_evaluation_agent(
            llm=llm,
            db=db,
            category_slug=state["category_slug"],
            action_text=state["action_text"],
            decision=decision_obj,
            outcome=outcome_obj,
            turn_number=state["current_turn"],
            difficulty=state.get("current_difficulty", "Intermediate"),
            prior_scores=state.get("prior_scores", []),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "evaluation": eval_out.model_dump(),
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def difficulty_node(state: SimulationTurnState) -> dict[str, Any]:
        turn_score = float(state["evaluation"]["overall_score"])
        scores = list(state.get("prior_scores", [])) + [turn_score]
        adj, rec = run_adaptive_difficulty_agent(
            current_difficulty=state.get("current_difficulty", "Intermediate"),  # type: ignore[arg-type]
            recent_scores=scores,
            turns_since_last_change=int(state.get("turns_since_last_difficulty_change", 0)),
            adaptive_enabled=bool(state.get("adaptive_enabled", True)),
            category_slug=state["category_slug"],
            explicit_hint_requested=bool(state.get("explicit_hint_requested", False)),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "difficulty_adjustment": adj.model_dump(),
            "current_difficulty": adj.new_difficulty,
            "agent_executions": logs,
        }

    def critic_node(state: SimulationTurnState) -> dict[str, Any]:
        retries = int(state.get("retry_count", 0))
        max_retries = int(state.get("max_retries", 3))
        ev = state["evaluation"]
        verdict, rec = run_critic_for_turn(
            llm=llm,
            messages=state["character_interaction"].get("messages", []),
            evaluation_score=float(ev["overall_score"]),
            evidence_count=len(ev.get("evidence_references", [])),
            retry_count=retries,
            max_retries=max_retries,
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "validation_result": verdict.model_dump(),
            "retry_count": retries if verdict.is_valid else retries + 1,
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def report_node(state: SimulationTurnState) -> dict[str, Any]:
        ev = state["evaluation"]
        all_scores = list(state.get("prior_scores", [])) + [float(ev["overall_score"])]
        avg_score = round(sum(all_scores) / len(all_scores), 2)
        all_decs = list(state.get("decision_records", [])) + [
            {
                "turn_number": state["current_turn"],
                "action_text": state["action_text"],
                "turn_score": ev["overall_score"],
                "consequences_summary": state["outcome"]["outcome_description"],
            }
        ]
        report, rec = run_feedback_report_agent(
            llm=llm,
            scenario_title=state["scenario_title"],
            category_slug=state["category_slug"],
            overall_score=avg_score,
            dimension_scores=ev["dimension_scores"],
            decisions=all_decs,
            completed_objectives=state.get("completed_objectives", []),
            all_objectives=state.get("learning_objectives", []),
            difficulty_progression=state.get("difficulty_history", []),
            active_branch=state.get("active_branch", "baseline"),
        )
        logs = list(state.get("agent_executions", []))
        logs.append(rec.model_dump())
        return {
            "final_report": report.model_dump(),
            "agent_executions": logs,
            "tokens_total": state.get("tokens_total", 0) + rec.tokens_input + rec.tokens_output,
        }

    def route_after_critic(state: SimulationTurnState) -> str:
        verdict = state.get("validation_result", {})
        if not verdict.get("is_valid", True) and int(state.get("retry_count", 0)) <= int(state.get("max_retries", 3)):
            return "character_interaction"
        if state.get("scenario_completed", False):
            return "feedback_report"
        return END

    graph = StateGraph(SimulationTurnState)
    graph.add_node("memory_retrieve", memory_node)
    graph.add_node("decision_analysis", decision_node)
    graph.add_node("environment_simulation", environment_node)
    graph.add_node("character_interaction", character_node)
    graph.add_node("outcome_generation", outcome_node)
    graph.add_node("performance_evaluation", evaluation_node)
    graph.add_node("adaptive_difficulty", difficulty_node)
    graph.add_node("critic_validation", critic_node)
    graph.add_node("feedback_report", report_node)

    graph.add_edge(START, "memory_retrieve")
    graph.add_edge("memory_retrieve", "decision_analysis")
    graph.add_edge("decision_analysis", "environment_simulation")
    graph.add_edge("environment_simulation", "character_interaction")
    graph.add_edge("character_interaction", "outcome_generation")
    graph.add_edge("outcome_generation", "performance_evaluation")
    graph.add_edge("performance_evaluation", "adaptive_difficulty")
    graph.add_edge("adaptive_difficulty", "critic_validation")
    graph.add_conditional_edges(
        "critic_validation",
        route_after_critic,
        {
            "character_interaction": "character_interaction",
            "feedback_report": "feedback_report",
            END: END,
        },
    )
    graph.add_edge("feedback_report", END)
    return graph.compile()


def execute_simulation_turn(
    *,
    llm: GeminiLLMService,
    db: Session | None,
    state: SimulationTurnState,
) -> SimulationTurnState:
    settings = get_settings()
    state.setdefault("retry_count", 0)
    state.setdefault("max_retries", settings.max_agent_retries)
    state.setdefault("agent_executions", [])
    state.setdefault("tokens_total", 0)
    state.setdefault("generation_mode", llm.mode)
    app = build_simulation_workflow(llm=llm, db=db)
    return app.invoke(state)


def get_workflow_topology() -> dict[str, Any]:
    """Return structured LangGraph node/edge topology for the Agent Monitoring dashboard."""
    return {
        "scenario_generation": {
            "name": "Workflow A: Autonomous Scenario Generation",
            "nodes": [
                {"id": "supervisor", "label": "Supervisor Agent", "role": "Orchestration & goal interpretation"},
                {"id": "scenario_planning", "label": "Scenario Planning Agent", "role": "Objectives, constraints & branches"},
                {"id": "character_generation", "label": "Character Generation Agent", "role": "Distinct stakeholder personas"},
                {"id": "environment_init", "label": "Environment Initialization", "role": "Bounded state variables"},
                {"id": "critic_validation", "label": "Critic & Validation Agent", "role": "Safety, realism & retry gate"},
            ],
            "edges": [
                {"from": "supervisor", "to": "scenario_planning"},
                {"from": "scenario_planning", "to": "character_generation"},
                {"from": "character_generation", "to": "environment_init"},
                {"from": "environment_init", "to": "critic_validation"},
                {"from": "critic_validation", "to": "scenario_planning", "condition": "revise (max retries)"},
            ],
        },
        "interactive_simulation": {
            "name": "Workflow B: Interactive Simulation Turn",
            "nodes": [
                {"id": "memory_retrieve", "label": "Memory Agent", "role": "Historical context retrieval"},
                {"id": "decision_analysis", "label": "Decision Analysis Agent", "role": "Intent, risk & injection check"},
                {"id": "environment_simulation", "label": "Environment Simulation Agent", "role": "State deltas & dynamic events"},
                {"id": "character_interaction", "label": "Character Interaction Agent", "role": "Persona-consistent dialogue"},
                {"id": "outcome_generation", "label": "Outcome Generation Agent", "role": "Branching & completion guard"},
                {"id": "performance_evaluation", "label": "Performance Evaluation Agent", "role": "Weighted rubric + evidence"},
                {"id": "adaptive_difficulty", "label": "Adaptive Difficulty Agent", "role": "Rolling threshold & cooldown"},
                {"id": "critic_validation", "label": "Critic & Validation Agent", "role": "Leakage, fairness & safety gate"},
                {"id": "feedback_report", "label": "Feedback & Report Agent", "role": "Debrief & improvement plan"},
            ],
            "edges": [
                {"from": "memory_retrieve", "to": "decision_analysis"},
                {"from": "decision_analysis", "to": "environment_simulation"},
                {"from": "environment_simulation", "to": "character_interaction"},
                {"from": "character_interaction", "to": "outcome_generation"},
                {"from": "outcome_generation", "to": "performance_evaluation"},
                {"from": "performance_evaluation", "to": "adaptive_difficulty"},
                {"from": "adaptive_difficulty", "to": "critic_validation"},
                {"from": "critic_validation", "to": "character_interaction", "condition": "regenerate on fail"},
                {"from": "critic_validation", "to": "feedback_report", "condition": "if completed"},
            ],
        },
    }
