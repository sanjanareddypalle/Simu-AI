"""Deterministic evaluation scoring, difficulty adaptation, and state-transition rules."""

from __future__ import annotations

from typing import Any

from app.schemas.agents import AdaptiveDifficultyOutput, DifficultyLevel

DEFAULT_WEIGHTS: dict[str, float] = {
    "decision_making": 0.25,
    "problem_solving": 0.25,
    "communication": 0.20,
    "domain_knowledge": 0.20,
    "adaptability": 0.10,
}

DIFFICULTY_LADDER: list[DifficultyLevel] = ["Beginner", "Intermediate", "Advanced", "Expert"]


def clamp_score(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return round(max(low, min(high, float(value))), 2)


def normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    if not weights:
        return dict(DEFAULT_WEIGHTS)
    positive = {k: max(0.0, float(v)) for k, v in weights.items() if float(v) >= 0}
    total = sum(positive.values())
    if total <= 0:
        return dict(DEFAULT_WEIGHTS)
    return {k: round(v / total, 4) for k, v in positive.items()}


def compute_weighted_score(
    dimension_scores: dict[str, float],
    dimension_weights: dict[str, float] | None = None,
) -> tuple[float, dict[str, float], dict[str, float]]:
    """Deterministically compute a 0..100 score from rubric dimensions and weights."""
    norm_weights = normalize_weights(dimension_weights)
    clamped_scores: dict[str, float] = {}
    weighted_sum = 0.0
    for dim, weight in norm_weights.items():
        val = clamp_score(dimension_scores.get(dim, 60.0))
        clamped_scores[dim] = val
        weighted_sum += val * weight
    return clamp_score(weighted_sum), clamped_scores, norm_weights


def competency_label(score: float) -> str:
    if score >= 85:
        return "Expert"
    if score >= 72:
        return "Proficient"
    if score >= 58:
        return "Developing"
    return "Foundational"


def adjust_difficulty(
    *,
    current_difficulty: DifficultyLevel,
    recent_scores: list[float],
    turns_since_last_change: int,
    adaptive_enabled: bool,
    min_observations: int = 2,
    cooldown_turns: int = 2,
    category_slug: str = "general",
) -> AdaptiveDifficultyOutput:
    """Adjust difficulty using rolling averages, observation minimums, and cooldowns."""
    window = recent_scores[-3:] if recent_scores else []
    rolling = round(sum(window) / len(window), 2) if window else 65.0

    if not adaptive_enabled:
        return AdaptiveDifficultyOutput(
            previous_difficulty=current_difficulty,
            new_difficulty=current_difficulty,
            changed=False,
            reason="Automatic difficulty adaptation is disabled for this session.",
            rolling_score=rolling,
            observations_considered=len(window),
            hint_triggered=False,
            optional_hint=None,
        )

    if len(recent_scores) < min_observations:
        return AdaptiveDifficultyOutput(
            previous_difficulty=current_difficulty,
            new_difficulty=current_difficulty,
            changed=False,
            reason=f"Holding difficulty: {len(recent_scores)}/{min_observations} required observations collected.",
            rolling_score=rolling,
            observations_considered=len(recent_scores),
            hint_triggered=False,
            optional_hint=None,
        )

    if turns_since_last_change < cooldown_turns:
        return AdaptiveDifficultyOutput(
            previous_difficulty=current_difficulty,
            new_difficulty=current_difficulty,
            changed=False,
            reason=f"Cooldown active ({turns_since_last_change}/{cooldown_turns} turns since last change).",
            rolling_score=rolling,
            observations_considered=len(window),
            hint_triggered=rolling < 55.0,
            optional_hint=_hint_for_category(category_slug) if rolling < 55.0 else None,
        )

    idx = DIFFICULTY_LADDER.index(current_difficulty)
    new_diff = current_difficulty
    reason = f"Maintaining {current_difficulty}: rolling score ({rolling}) is within target band."
    hint_triggered = False
    hint_text: str | None = None

    if rolling >= 82.0 and idx < len(DIFFICULTY_LADDER) - 1:
        new_diff = DIFFICULTY_LADDER[idx + 1]
        reason = f"Strong sustained performance (rolling avg {rolling} >= 82). Escalating complexity to {new_diff}."
    elif rolling < 52.0:
        hint_triggered = True
        hint_text = _hint_for_category(category_slug)
        if idx > 0:
            new_diff = DIFFICULTY_LADDER[idx - 1]
            reason = f"Repeated challenge detected (rolling avg {rolling} < 52). Stepping down to {new_diff} and offering a coaching hint."
        else:
            reason = f"Rolling avg {rolling} < 52 at Beginner level. Providing a targeted coaching hint."

    return AdaptiveDifficultyOutput(
        previous_difficulty=current_difficulty,
        new_difficulty=new_diff,
        changed=(new_diff != current_difficulty),
        reason=reason,
        rolling_score=rolling,
        observations_considered=len(window),
        hint_triggered=hint_triggered,
        optional_hint=hint_text,
    )


def _hint_for_category(category_slug: str) -> str:
    hints = {
        "cybersecurity-incident-response": "Focus on isolating affected accounts/endpoints first, preserving logs as evidence, and aligning updates with the Incident Manager before broad external announcements.",
        "corporate-crisis-management": "Balance technical triage with transparent stakeholder communication: acknowledge impact, confirm next update time, and assign clear owners.",
        "customer-service-training": "Lead with empathy, verify order/policy facts clearly, and propose a concrete resolution option with timelines.",
        "software-engineering-simulation": "Check recent release diffs and telemetry before making speculative changes; evaluate rollback vs. hotfix tradeoffs with QA and DevOps.",
        "interview-preparation": "Clarify assumptions first, break your design into trade-offs, and narrate how you would test and monitor the solution.",
        "emergency-preparedness": "Prioritize people safety, clear escalation chains, and approved coordination guidance (educational exercise only).",
        "business-decision-making": "Quantify cash runway impact, compare short-term cost control vs. long-term growth risk, and align leadership stakeholders.",
    }
    return hints.get(
        category_slug,
        "State your priority clearly, coordinate with relevant stakeholders, and explain the risk tradeoff behind your next action.",
    )


def apply_deterministic_env_guards(
    current_env: dict[str, Any],
    proposed_delta: dict[str, Any],
) -> dict[str, Any]:
    """Safely merge environment deltas with strict bounds (no arbitrary keys dropped/corrupted)."""
    updated = dict(current_env)
    numeric_bounded_keys = {
        "containment_level",
        "system_stability",
        "stakeholder_trust",
        "evidence_integrity",
        "threat_level",
        "customer_satisfaction",
        "service_availability",
        "team_alignment",
        "budget_health",
        "readiness_score",
        "risk_index",
    }
    for key, val in proposed_delta.items():
        if key in numeric_bounded_keys and isinstance(val, (int, float)):
            base = updated.get(key, 50)
            if isinstance(base, (int, float)):
                updated[key] = int(round(max(0.0, min(100.0, float(val)))))
            else:
                updated[key] = int(round(max(0.0, min(100.0, float(val)))))
        elif isinstance(val, (str, bool, int, float)) and not str(key).startswith("__"):
            updated[key] = val
    return updated


def validate_state_transition(current_status: str, target_status: str) -> bool:
    allowed = {
        "active": {"active", "paused", "completed"},
        "paused": {"active", "completed"},
        "completed": {"completed"},
    }
    return target_status in allowed.get(current_status, set())
