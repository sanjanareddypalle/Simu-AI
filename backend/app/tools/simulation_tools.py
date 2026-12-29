"""Explicit, permission-bounded tools available to SimuVerse AI agents.

No unrestricted shell execution, arbitrary SQL, or external network access is exposed.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.evaluation.scoring import (
    adjust_difficulty,
    apply_deterministic_env_guards,
    compute_weighted_score,
)
from app.memory.memory_store import retrieve_relevant_memories
from app.models.entities import EvaluationRubric, ScenarioTemplate
from app.schemas.agents import AgentToolCallRecord, DifficultyLevel

APPROVED_KNOWLEDGE_BASE: dict[str, list[str]] = {
    "cybersecurity-incident-response": [
        "Preserve forensic logs and authentication records before wiping or resetting affected hosts.",
        "Contain suspected compromised identities via session revocation and password rotation (simulated guidance).",
        "Escalate confirmed anomalous activity promptly to the Incident Manager and document timelines.",
        "Verify suspicious emails out-of-band rather than replying to or clicking embedded links.",
    ],
    "corporate-crisis-management": [
        "Acknowledge customer impact early with verified facts; avoid unconfirmed root-cause claims.",
        "Establish a regular stakeholder update cadence and designate a single communications lead.",
        "Prioritize service restoration and high-impact customer mitigation simultaneously.",
    ],
    "customer-service-training": [
        "Validate the customer's frustration empathetically before explaining policy boundaries.",
        "Verify order details and product warranty terms accurately prior to committing to refunds.",
        "Provide clear next steps, timelines, and escalation options when needed.",
    ],
    "software-engineering-simulation": [
        "Correlate deployment timestamps with error rates, latency spikes, and recent config changes.",
        "Prefer safe rollback or feature-flag mitigation when blast radius exceeds quick hotfix confidence.",
        "Coordinate verification criteria with QA and release ownership with Product Management.",
    ],
    "interview-preparation": [
        "Clarify functional and non-functional requirements before proposing architecture.",
        "Discuss explicit trade-offs (latency vs. consistency, cost vs. resilience) clearly.",
        "Educational coaching only: never evaluate protected personal attributes.",
    ],
    "emergency-preparedness": [
        "Educational exercise only — not a substitute for official emergency services or workplace safety plans.",
        "Prioritize personnel accountability, clear radio/comms channels, and designated escalation leads.",
    ],
    "business-decision-making": [
        "Evaluate cash runway, gross margin drivers, and customer churn together before cutting investments.",
        "Align cross-functional stakeholders with measurable milestones and review checkpoints.",
    ],
}


def tool_retrieve_templates(db: Session | None, category_slug: str) -> tuple[list[dict[str, Any]], AgentToolCallRecord]:
    results: list[dict[str, Any]] = []
    if db is not None:
        templates = db.query(ScenarioTemplate).limit(10).all()
        for t in templates:
            if t.category and t.category.slug == category_slug:
                results.append({"id": t.id, "title": t.title, "difficulty": t.difficulty})
    record = AgentToolCallRecord(
        tool_name="retrieve_scenario_templates",
        arguments_summary=f"category_slug={category_slug}",
        result_summary=f"Returned {len(results)} template(s)",
    )
    return results, record


def tool_retrieve_rubric(db: Session | None, category_slug: str) -> tuple[dict[str, float], AgentToolCallRecord]:
    weights: dict[str, float] = {
        "decision_making": 0.25,
        "problem_solving": 0.25,
        "communication": 0.20,
        "domain_knowledge": 0.20,
        "adaptability": 0.10,
    }
    source = "default_weights"
    if db is not None:
        rubrics = db.query(EvaluationRubric).all()
        for r in rubrics:
            if r.criteria and (r.is_default or (category_slug in r.name.lower())):
                extracted = {
                    c.get("key", ""): float(c.get("weight", 0.0))
                    for c in r.criteria
                    if isinstance(c, dict) and c.get("key")
                }
                if extracted:
                    weights = extracted
                    source = f"rubric:{r.name}"
                    if category_slug in r.name.lower():
                        break
    record = AgentToolCallRecord(
        tool_name="retrieve_evaluation_rubric",
        arguments_summary=f"category_slug={category_slug}",
        result_summary=f"Loaded {source} ({len(weights)} criteria)",
    )
    return weights, record


def tool_retrieve_memory(
    db: Session | None, user_id: str, session_id: str | None, query: str
) -> tuple[list[dict[str, Any]], AgentToolCallRecord]:
    if db is None:
        items: list[dict[str, Any]] = []
    else:
        items = retrieve_relevant_memories(
            db, user_id=user_id, session_id=session_id, query=query, limit=6
        )
    record = AgentToolCallRecord(
        tool_name="retrieve_session_memory",
        arguments_summary=f"session_id={session_id or 'global'}, query_len={len(query)}",
        result_summary=f"Retrieved {len(items)} memory item(s)",
    )
    return items, record


def tool_retrieve_approved_kb(category_slug: str) -> tuple[list[str], AgentToolCallRecord]:
    docs = APPROVED_KNOWLEDGE_BASE.get(category_slug, APPROVED_KNOWLEDGE_BASE["cybersecurity-incident-response"])
    record = AgentToolCallRecord(
        tool_name="retrieve_approved_knowledge_base",
        arguments_summary=f"category_slug={category_slug}",
        result_summary=f"Returned {len(docs)} approved guideline(s)",
    )
    return docs, record


def tool_calculate_score(
    dimension_scores: dict[str, float],
    dimension_weights: dict[str, float],
) -> tuple[tuple[float, dict[str, float], dict[str, float]], AgentToolCallRecord]:
    result = compute_weighted_score(dimension_scores, dimension_weights)
    record = AgentToolCallRecord(
        tool_name="calculate_performance_score",
        arguments_summary=f"dims={list(dimension_scores.keys())}",
        result_summary=f"Computed overall_score={result[0]}",
    )
    return result, record


def tool_update_environment(
    current_env: dict[str, Any], proposed_delta: dict[str, Any]
) -> tuple[dict[str, Any], AgentToolCallRecord]:
    updated = apply_deterministic_env_guards(current_env, proposed_delta)
    record = AgentToolCallRecord(
        tool_name="update_validated_environment",
        arguments_summary=f"keys={list(proposed_delta.keys())}",
        result_summary=f"Applied bounded update ({len(updated)} vars)",
    )
    return updated, record


def tool_adjust_difficulty(
    *,
    current_difficulty: DifficultyLevel,
    recent_scores: list[float],
    turns_since_last_change: int,
    adaptive_enabled: bool,
    category_slug: str,
    min_observations: int,
    cooldown_turns: int,
):
    output = adjust_difficulty(
        current_difficulty=current_difficulty,
        recent_scores=recent_scores,
        turns_since_last_change=turns_since_last_change,
        adaptive_enabled=adaptive_enabled,
        min_observations=min_observations,
        cooldown_turns=cooldown_turns,
        category_slug=category_slug,
    )
    record = AgentToolCallRecord(
        tool_name="adjust_difficulty",
        arguments_summary=f"current={current_difficulty}, obs={len(recent_scores)}",
        result_summary=f"next={output.new_difficulty}, changed={output.changed}",
    )
    return output, record


def tool_check_completion(
    *, current_turn: int, max_turns: int, completed_objectives: list[str], all_objectives: list[str], branch_name: str
) -> tuple[tuple[bool, str], AgentToolCallRecord]:
    if current_turn >= max_turns:
        res = (True, f"Reached maximum turn limit ({max_turns}).")
    elif all_objectives and len(completed_objectives) >= len(all_objectives) and current_turn >= 3:
        res = (True, "All scenario learning objectives satisfied.")
    elif branch_name in {"critical_failure", "resolved_exemplary"} and current_turn >= 4:
        res = (True, f"Terminal simulation branch reached: {branch_name}.")
    else:
        res = (False, "Simulation remains active.")
    record = AgentToolCallRecord(
        tool_name="check_scenario_completion",
        arguments_summary=f"turn={current_turn}/{max_turns}, branch={branch_name}",
        result_summary=f"completed={res[0]}",
    )
    return res, record


def list_mcp_tool_manifest() -> list[dict[str, str]]:
    """Read-only tool manifest exposed for optional MCP inspection."""
    return [
        {"name": "retrieve_scenario_templates", "permission": "read_only", "description": "Fetch scenario templates by category"},
        {"name": "retrieve_evaluation_rubric", "permission": "read_only", "description": "Fetch active weighted evaluation rubric"},
        {"name": "retrieve_session_memory", "permission": "read_only", "description": "Fetch relevant learner simulation memory"},
        {"name": "retrieve_approved_knowledge_base", "permission": "read_only", "description": "Fetch approved domain training guidance"},
        {"name": "calculate_performance_score", "permission": "compute_only", "description": "Deterministic weighted score calculator"},
        {"name": "check_scenario_completion", "permission": "compute_only", "description": "Evaluate completion criteria"},
    ]
