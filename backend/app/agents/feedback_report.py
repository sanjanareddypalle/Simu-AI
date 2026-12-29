"""Agent 12: Feedback and Report Agent — generates final debrief, alternatives, and improvement plan."""

from __future__ import annotations

import time
from typing import Any

from app.prompts.templates import FEEDBACK_SYSTEM
from app.schemas.agents import AgentExecutionRecord, FeedbackReportOutput
from app.services.llm_service import GeminiLLMService


def run_feedback_report_agent(
    *,
    llm: GeminiLLMService,
    scenario_title: str,
    category_slug: str,
    overall_score: float,
    dimension_scores: dict[str, float],
    decisions: list[dict[str, Any]],
    completed_objectives: list[str],
    all_objectives: list[str],
    difficulty_progression: list[dict[str, Any]],
    active_branch: str,
) -> tuple[FeedbackReportOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> FeedbackReportOutput:
        strong = [d for d in decisions if float(d.get("turn_score", 0)) >= 72]
        weak = [d for d in decisions if float(d.get("turn_score", 0)) < 55]
        missed = [o for o in all_objectives if o not in completed_objectives]

        weakest_dim = min(dimension_scores, key=dimension_scores.get) if dimension_scores else "communication"
        strongest_dim = max(dimension_scores, key=dimension_scores.get) if dimension_scores else "decision_making"

        exec_sum = (
            f"Completed '{scenario_title}' on branch '{active_branch}' with an overall weighted score of "
            f"{overall_score:.1f}/100, satisfying {len(completed_objectives)} of {len(all_objectives)} learning objectives. "
            f"Strongest observed dimension: {strongest_dim.replace('_', ' ').title()}; "
            f"primary growth opportunity: {weakest_dim.replace('_', ' ').title()}."
        )
        good_list = [
            f"Turn {d.get('turn_number')}: '{str(d.get('action_text', ''))[:90]}' (Score: {d.get('turn_score')})"
            for d in strong[:4]
        ] or ["Demonstrated consistent participation across the scenario timeline."]

        poor_list = [
            f"Turn {d.get('turn_number')}: '{str(d.get('action_text', ''))[:90]}' — {d.get('consequences_summary') or 'Missed clearer prioritization or stakeholder alignment.'}"
            for d in weak[:4]
        ] or ["No critically low-scoring decisions recorded during this run."]

        alternatives = [
            "Open early turns by confirming scope with evidence owners before triggering disruptive containment actions.",
            "Pair every technical step with a stakeholder communication checkpoint and documented owner.",
            "Revisit high-risk assumptions explicitly when new environment events shift priority.",
        ]
        missed_list = [f"Objective not fully demonstrated: {m}" for m in missed[:4]] or [
            "All configured scenario objectives were addressed during the simulation."
        ]
        plan = [
            f"Target {weakest_dim.replace('_', ' ').title()} by practicing explicit structured briefings with verifiable evidence.",
            "Use a prioritized decision checklist: (1) Verify facts, (2) Protect safety/evidence, (3) Contain impact, (4) Communicate status.",
            "Replay the scenario at a higher difficulty level to test resilience against compounding secondary events.",
        ]
        recs = [
            "Corporate Crisis Management — CloudPay Global Service Disruption",
            "Software Engineering Simulation — Post-Release API Latency Meltdown",
            "Business Decision-Making — Horizon Cloud Runway Pivot",
        ]
        if category_slug != "cybersecurity-incident-response":
            recs.insert(0, "Cybersecurity Incident Response — The Midnight Security Alert")

        return FeedbackReportOutput(
            executive_summary=exec_sum,
            good_decisions=good_list,
            poor_decisions=poor_list,
            alternative_approaches=alternatives,
            missed_opportunities=missed_list,
            improvement_plan=plan,
            recommended_simulations=recs[:4],
        )

    prompt = (
        f"Scenario: {scenario_title} ({category_slug})\nOverall score: {overall_score}\n"
        f"Dimensions: {dimension_scores}\nBranch: {active_branch}\n"
        f"Decisions: {decisions[:10]}\nDifficulty progression: {difficulty_progression}"
    )
    res = llm.generate_structured(
        system_instruction=FEEDBACK_SYSTEM,
        prompt=prompt,
        schema=FeedbackReportOutput,
        demo_factory=_demo,
    )
    output: FeedbackReportOutput = res.parsed  # type: ignore[assignment]
    record = AgentExecutionRecord(
        agent_name="Feedback and Report Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Generated debrief report with {len(output.good_decisions)} strength(s) and {len(output.improvement_plan)} coaching step(s).",
    )
    return output, record
