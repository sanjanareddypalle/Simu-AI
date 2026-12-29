"""Agent 10: Critic and Validation Agent — audits realism, consistency, safety, and fairness."""

from __future__ import annotations

import time
from typing import Any

from app.core.security import moderate_content
from app.prompts.templates import CRITIC_SYSTEM
from app.schemas.agents import AgentExecutionRecord, CriticValidationOutput
from app.services.llm_service import GeminiLLMService


def run_critic_for_scenario(
    *,
    llm: GeminiLLMService,
    scenario_plan: dict[str, Any],
    characters: list[dict[str, Any]],
    retry_count: int,
    max_retries: int,
) -> tuple[CriticValidationOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> CriticValidationOutput:
        issues: list[str] = []
        checks: list[str] = []
        combined_text = f"{scenario_plan.get('title', '')} {scenario_plan.get('description', '')}"
        safe, _ = moderate_content(combined_text)
        if not safe:
            issues.append("Scenario text triggered safety moderation policy.")
        else:
            checks.append("content_safety")

        if len(scenario_plan.get("learning_objectives", [])) < 2:
            issues.append("At least 2 measurable learning objectives are required.")
        else:
            checks.append("objectives_defined")

        if len(scenario_plan.get("branching_blueprint", [])) < 3:
            issues.append("Scenario must include at least 3 distinct outcome branches.")
        else:
            checks.append("branching_completeness")

        if len(characters) < 2:
            issues.append("At least 2 virtual characters are required.")
        else:
            checks.append("character_diversity")

        keys = [c.get("character_key") for c in characters]
        if len(keys) != len(set(keys)):
            issues.append("Duplicate character keys detected.")
        else:
            checks.append("character_uniqueness")

        is_valid = len(issues) == 0 or retry_count >= max_retries
        return CriticValidationOutput(
            is_valid=is_valid,
            checks_passed=checks,
            issues=issues,
            revision_instructions="; ".join(issues) if issues else "",
            affected_stage="scenario_planning" if any("objective" in i or "branch" in i for i in issues) else "character_generation",
            safety_passed=safe,
            fairness_passed=True,
        )

    prompt = f"Audit scenario plan & characters. Retry {retry_count}/{max_retries}.\nPlan: {scenario_plan}\nChars: {characters}"
    res = llm.generate_structured(
        system_instruction=CRITIC_SYSTEM,
        prompt=prompt,
        schema=CriticValidationOutput,
        demo_factory=_demo,
    )
    output: CriticValidationOutput = res.parsed  # type: ignore[assignment]
    if retry_count >= max_retries and not output.is_valid and output.safety_passed:
        output.is_valid = True
        output.issues.append(f"Accepted after reaching max retry limit ({max_retries}).")
    record = AgentExecutionRecord(
        agent_name="Critic and Validation Agent",
        workflow_name="scenario_generation",
        status="completed" if output.is_valid else "retried",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=retry_count,
        validation_passed=output.is_valid,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Validation {'PASSED' if output.is_valid else 'REVISION_REQUESTED'} ({len(output.checks_passed)} checks passed, {len(output.issues)} issue(s)).",
    )
    return output, record


def run_critic_for_turn(
    *,
    llm: GeminiLLMService,
    messages: list[dict[str, Any]],
    evaluation_score: float,
    evidence_count: int,
    retry_count: int,
    max_retries: int,
) -> tuple[CriticValidationOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> CriticValidationOutput:
        issues: list[str] = []
        checks: list[str] = []
        all_text = " ".join(str(m.get("content", "")) for m in messages)
        safe, _ = moderate_content(all_text)
        if not safe:
            issues.append("Generated dialogue flagged by safety check.")
        else:
            checks.append("dialogue_safety")

        # Prevent hidden rubric leakage in character dialogue
        lower = all_text.lower()
        leak_terms = ["dimension_weights", "evaluation_criteria", "hidden rubric", "overall_score="]
        if any(t in lower for t in leak_terms):
            issues.append("Dialogue inadvertently leaked hidden evaluation metadata.")
        else:
            checks.append("no_rubric_leakage")

        if not (0.0 <= evaluation_score <= 100.0):
            issues.append("Evaluation score out of valid [0, 100] range.")
        else:
            checks.append("score_bounds")

        if evidence_count < 1:
            issues.append("Performance evaluation must reference concrete interaction evidence.")
        else:
            checks.append("evidence_grounded")

        is_valid = len(issues) == 0 or retry_count >= max_retries
        return CriticValidationOutput(
            is_valid=is_valid,
            checks_passed=checks,
            issues=issues,
            revision_instructions="; ".join(issues) if issues else "",
            affected_stage="character_interaction" if any("leak" in i or "dialogue" in i for i in issues) else "performance_evaluation",
            safety_passed=safe,
            fairness_passed=(evidence_count >= 1),
        )

    prompt = f"Validate turn output. Score={evaluation_score}, Evidence={evidence_count}, Messages={messages}"
    res = llm.generate_structured(
        system_instruction=CRITIC_SYSTEM,
        prompt=prompt,
        schema=CriticValidationOutput,
        demo_factory=_demo,
    )
    output: CriticValidationOutput = res.parsed  # type: ignore[assignment]
    if retry_count >= max_retries and not output.is_valid and output.safety_passed:
        output.is_valid = True
    record = AgentExecutionRecord(
        agent_name="Critic and Validation Agent",
        workflow_name="interactive_simulation",
        status="completed" if output.is_valid else "retried",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=retry_count,
        validation_passed=output.is_valid,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Turn validation {'PASSED' if output.is_valid else 'REVISION_REQUESTED'} ({len(output.checks_passed)} checks).",
    )
    return output, record
