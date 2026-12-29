"""Agent 2: Scenario Planning Agent — structures objectives, environment, and branching blueprint."""

from __future__ import annotations

import time
from typing import Any

from sqlalchemy.orm import Session

from app.agents.domain_catalog import get_blueprint
from app.core.security import wrap_untrusted_data
from app.evaluation.scoring import DEFAULT_WEIGHTS
from app.prompts.templates import SCENARIO_PLANNER_SYSTEM
from app.schemas.agents import AgentExecutionRecord, BranchSpec, ScenarioPlanOutput
from app.services.llm_service import GeminiLLMService
from app.tools.simulation_tools import tool_retrieve_approved_kb, tool_retrieve_templates


def run_scenario_planning_agent(
    *,
    llm: GeminiLLMService,
    db: Session | None,
    request_data: dict[str, Any],
    revision_feedback: str = "",
) -> tuple[ScenarioPlanOutput, AgentExecutionRecord]:
    started = time.perf_counter()
    category_slug = request_data.get("category_slug", "cybersecurity-incident-response")
    templates, t_rec = tool_retrieve_templates(db, category_slug)
    kb_docs, kb_rec = tool_retrieve_approved_kb(category_slug)
    bp = get_blueprint(category_slug)

    def _demo() -> ScenarioPlanOutput:
        title = (request_data.get("title") or "").strip() or bp["default_title"]
        industry = (request_data.get("industry") or "").strip() or bp["industry"]
        difficulty = request_data.get("difficulty", "Intermediate")
        objectives = request_data.get("learning_objectives") or bp["objectives"]
        if isinstance(objectives, list) and len(objectives) < 2:
            objectives = bp["objectives"]
        context = (request_data.get("context") or "").strip()
        description = bp["description"]
        if context:
            description = f"{description} Additional context: {context[:400]}"
        if revision_feedback:
            description = f"{description} [Refined: {revision_feedback[:160]}]"

        env = dict(bp["environment"])
        env["difficulty_level"] = difficulty
        env["revision_note"] = "refined" if revision_feedback else "initial"

        branches = [
            BranchSpec(
                branch_id="resolved_exemplary",
                label="Exemplary Resolution & Recovery",
                trigger_condition="Consistent evidence-backed decisions, proactive escalation, and stakeholder alignment",
                narrative_summary="The team contains risk cleanly, preserves trust, and documents actionable lessons learned.",
                outcome_type="exemplary",
            ),
            BranchSpec(
                branch_id="partial_containment",
                label="Partial Containment with Tradeoffs",
                trigger_condition="Mixed prioritization or delayed stakeholder communication",
                narrative_summary="Core impact is mitigated, though avoidable delays or communication gaps remain for debrief.",
                outcome_type="partial",
            ),
            BranchSpec(
                branch_id="escalating_disruption",
                label="Escalating Risk & Disruption",
                trigger_condition="Unverified assumptions, neglected evidence, or missed escalation triggers",
                narrative_summary="Unaddressed risks compound pressure across teams until corrective recovery actions are taken.",
                outcome_type="escalated",
            ),
        ]
        return ScenarioPlanOutput(
            title=title[:200],
            subtitle=bp["subtitle"][:300],
            description=description,
            industry=industry,
            difficulty=difficulty,
            estimated_minutes=int(request_data.get("estimated_minutes", 20)),
            max_turns=int(request_data.get("max_turns", 8)),
            learning_objectives=[str(o) for o in objectives[:8]],
            constraints=str(request_data.get("constraints") or "Fictional organization and simulated metrics only."),
            initial_environment=env,
            success_conditions=[
                "Demonstrate evidence-based prioritization",
                "Communicate clearly with all relevant stakeholders",
                "Achieve at least 75% of scenario learning objectives",
            ],
            failure_conditions=[
                "Repeatedly bypass approved escalation guidance",
                "Allow core stability or trust metrics to fall below 20",
            ],
            branching_blueprint=branches,
            evaluation_criteria=request_data.get("evaluation_criteria") or dict(DEFAULT_WEIGHTS),
            opening_narrative=bp["opening"],
        )

    prompt = (
        f"Category: {category_slug}\nApproved Guidelines: {kb_docs}\n"
        f"Reference Templates: {len(templates)}\n"
        f"Requirements: {wrap_untrusted_data('scenario_request', str(request_data))}\n"
        f"Revision Feedback: {revision_feedback}"
    )
    res = llm.generate_structured(
        system_instruction=SCENARIO_PLANNER_SYSTEM,
        prompt=prompt,
        schema=ScenarioPlanOutput,
        demo_factory=_demo,
    )
    output: ScenarioPlanOutput = res.parsed  # type: ignore[assignment]
    record = AgentExecutionRecord(
        agent_name="Scenario Planning Agent",
        workflow_name="scenario_generation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        tool_calls=[t_rec, kb_rec],
        summary=f"Planned '{output.title}' with {len(output.learning_objectives)} objectives and {len(output.branching_blueprint)} outcome branches.",
    )
    return output, record
