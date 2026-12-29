"""Agent 11: Memory Agent — retrieves and persists relevant simulation context."""

from __future__ import annotations

import time
from typing import Any

from sqlalchemy.orm import Session

from app.memory.memory_store import store_memory
from app.schemas.agents import AgentExecutionRecord, MemoryRetrievalOutput
from app.tools.simulation_tools import tool_retrieve_memory


def run_memory_retrieve_agent(
    *,
    db: Session | None,
    user_id: str,
    session_id: str | None,
    query: str,
) -> tuple[MemoryRetrievalOutput, AgentExecutionRecord]:
    started = time.perf_counter()
    items, tool_rec = tool_retrieve_memory(db, user_id, session_id, query)
    output = MemoryRetrievalOutput(
        retrieved_items=items,
        summary=f"Retrieved {len(items)} relevant historical memory item(s) for continuity.",
    )
    record = AgentExecutionRecord(
        agent_name="Memory Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000),
        retry_count=0,
        validation_passed=True,
        tokens_input=0,
        tokens_output=0,
        tool_calls=[tool_rec],
        summary=output.summary,
    )
    return output, record


def persist_turn_memory(
    *,
    db: Session,
    user_id: str,
    session_id: str,
    turn_number: int,
    action_text: str,
    outcome_title: str,
    turn_score: float,
    difficulty: str,
    character_updates: list[dict[str, Any]],
) -> None:
    store_memory(
        db,
        user_id=user_id,
        session_id=session_id,
        memory_type="interaction",
        content=f"Turn {turn_number}: Learner acted '{action_text[:280]}' -> Outcome '{outcome_title}' (score {turn_score}, {difficulty}).",
        metadata={"turn": turn_number, "score": turn_score, "difficulty": difficulty},
        importance=min(1.0, 0.45 + abs(turn_score - 65.0) / 100.0),
    )
    if character_updates:
        summary = ", ".join(f"{c.get('sender_name')}: {c.get('updated_emotional_state')}" for c in character_updates)
        store_memory(
            db,
            user_id=user_id,
            session_id=session_id,
            memory_type="character",
            content=f"Turn {turn_number} stakeholder states: {summary}",
            metadata={"turn": turn_number},
            importance=0.4,
        )
