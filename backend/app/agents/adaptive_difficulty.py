"""Agent 9: Adaptive Difficulty Agent — adjusts difficulty via rolling thresholds & cooldowns."""

from __future__ import annotations

import time

from app.core.config import get_settings
from app.schemas.agents import (
    AdaptiveDifficultyOutput,
    AgentExecutionRecord,
    DifficultyLevel,
)
from app.tools.simulation_tools import tool_adjust_difficulty


def run_adaptive_difficulty_agent(
    *,
    current_difficulty: DifficultyLevel,
    recent_scores: list[float],
    turns_since_last_change: int,
    adaptive_enabled: bool,
    category_slug: str,
    explicit_hint_requested: bool = False,
) -> tuple[AdaptiveDifficultyOutput, AgentExecutionRecord]:
    started = time.perf_counter()
    settings = get_settings()
    output, tool_rec = tool_adjust_difficulty(
        current_difficulty=current_difficulty,
        recent_scores=recent_scores,
        turns_since_last_change=turns_since_last_change,
        adaptive_enabled=adaptive_enabled,
        category_slug=category_slug,
        min_observations=settings.difficulty_min_observations,
        cooldown_turns=settings.difficulty_cooldown_turns,
    )
    if explicit_hint_requested and not output.optional_hint:
        from app.evaluation.scoring import _hint_for_category

        output.hint_triggered = True
        output.optional_hint = _hint_for_category(category_slug)

    record = AgentExecutionRecord(
        agent_name="Adaptive Difficulty Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000),
        retry_count=0,
        validation_passed=True,
        tokens_input=0,
        tokens_output=0,
        tool_calls=[tool_rec],
        summary=f"{output.previous_difficulty} -> {output.new_difficulty} (changed={output.changed}, rolling={output.rolling_score}).",
    )
    return output, record
