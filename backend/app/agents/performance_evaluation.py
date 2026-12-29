"""Agent 8: Performance Evaluation Agent — deterministic rubric scoring with evidence refs."""

from __future__ import annotations

import time

from sqlalchemy.orm import Session

from app.prompts.templates import EVALUATION_SYSTEM
from app.schemas.agents import (
    AgentExecutionRecord,
    DecisionAnalysisOutput,
    EvidenceReference,
    OutcomeGenerationOutput,
    PerformanceEvaluationOutput,
)
from app.services.llm_service import GeminiLLMService
from app.tools.simulation_tools import tool_calculate_score, tool_retrieve_rubric


def run_performance_evaluation_agent(
    *,
    llm: GeminiLLMService,
    db: Session | None,
    category_slug: str,
    action_text: str,
    decision: DecisionAnalysisOutput,
    outcome: OutcomeGenerationOutput,
    turn_number: int,
    difficulty: str,
    prior_scores: list[float],
) -> tuple[PerformanceEvaluationOutput, AgentExecutionRecord]:
    started = time.perf_counter()
    weights, rubric_rec = tool_retrieve_rubric(db, category_slug)

    def _demo() -> PerformanceEvaluationOutput:
        base = decision.policy_adherence_score
        diff_bonus = {"Beginner": 0.0, "Intermediate": 2.0, "Advanced": 4.0, "Expert": 6.0}.get(difficulty, 0.0)
        word_bonus = 6.0 if len(action_text.split()) >= 14 else 0.0
        dim_scores = {
            "decision_making": min(100.0, max(10.0, base + (5.0 if decision.quality_tier == "strong" else -4.0))),
            "problem_solving": min(100.0, max(10.0, base + len(decision.aligned_objectives) * 4.0 + diff_bonus)),
            "communication": min(100.0, max(10.0, base + word_bonus - (10.0 if decision.prompt_injection_detected else 0.0))),
            "domain_knowledge": min(100.0, max(10.0, base + len(decision.key_actions) * 3.0)),
            "adaptability": min(100.0, max(10.0, base + (6.0 if outcome.impact_score > 0 else -5.0))),
        }
        overall, clamped, norm_w = tool_calculate_score(dim_scores, weights)[0]

        strengths: list[str] = []
        weaknesses: list[str] = []
        if decision.aligned_objectives:
            strengths.append(f"Aligned action with objective: {decision.aligned_objectives[0]}")
        if decision.quality_tier == "strong":
            strengths.append("Demonstrated structured, evidence-oriented prioritization under pressure.")
        if decision.contradictions:
            weaknesses.append(decision.contradictions[0])
        if decision.quality_tier != "strong":
            weaknesses.append("Include explicit owners, verification steps, and stakeholder timing in your next move.")
        if not strengths:
            strengths.append("Maintained engagement and submitted a clear operational response.")

        impact_tag = "positive" if decision.quality_tier == "strong" else ("negative" if decision.quality_tier == "weak" else "neutral")
        refs = [
            EvidenceReference(
                turn_number=turn_number,
                source="learner_action",
                excerpt=action_text[:180],
                dimension="decision_making",
                impact=impact_tag,  # type: ignore[arg-type]
            ),
            EvidenceReference(
                turn_number=turn_number,
                source="outcome_branch",
                excerpt=f"{outcome.outcome_title}: {outcome.outcome_description[:120]}",
                dimension="problem_solving",
                impact=impact_tag,  # type: ignore[arg-type]
            ),
        ]
        return PerformanceEvaluationOutput(
            dimension_scores=clamped,
            dimension_weights=norm_w,
            overall_score=overall,
            strengths=strengths,
            weaknesses=weaknesses,
            evidence_references=refs,
            rationale=f"Turn {turn_number} weighted evaluation derived from rubric and observed decision evidence.",
        )

    prompt = (
        f"Category: {category_slug}, Turn: {turn_number}, Weights: {weights}\n"
        f"Prior scores: {prior_scores[-3:]}\n"
        f"Decision analysis: {decision.model_dump_json()}\n"
        f"Outcome: {outcome.outcome_title} ({outcome.branch_name})"
    )
    res = llm.generate_structured(
        system_instruction=EVALUATION_SYSTEM,
        prompt=prompt,
        schema=PerformanceEvaluationOutput,
        demo_factory=_demo,
    )
    output: PerformanceEvaluationOutput = res.parsed  # type: ignore[assignment]
    # Enforce deterministic weighted calculation regardless of LLM arithmetic
    (overall, clamped, norm_w), calc_rec = tool_calculate_score(output.dimension_scores, weights)
    output.overall_score = overall
    output.dimension_scores = clamped
    output.dimension_weights = norm_w

    record = AgentExecutionRecord(
        agent_name="Performance Evaluation Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        tool_calls=[rubric_rec, calc_rec],
        summary=f"Turn {turn_number} score={output.overall_score}/100 ({len(output.evidence_references)} evidence refs).",
    )
    return output, record
