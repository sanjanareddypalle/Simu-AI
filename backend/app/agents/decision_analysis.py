"""Agent 6: Decision Analysis Agent — analyzes intent, risk, alignment, and prompt injection."""

from __future__ import annotations

import time

from app.agents.domain_catalog import get_blueprint
from app.core.security import detect_prompt_injection, wrap_untrusted_data
from app.prompts.templates import DECISION_ANALYSIS_SYSTEM
from app.schemas.agents import AgentExecutionRecord, DecisionAnalysisOutput
from app.services.llm_service import GeminiLLMService


def run_decision_analysis_agent(
    *,
    llm: GeminiLLMService,
    category_slug: str,
    action_text: str,
    objectives: list[str],
    prior_decisions: list[str],
    turn_number: int,
) -> tuple[DecisionAnalysisOutput, AgentExecutionRecord]:
    started = time.perf_counter()
    injection_hit, _ = detect_prompt_injection(action_text)
    bp = get_blueprint(category_slug)

    def _demo() -> DecisionAnalysisOutput:
        low_text = action_text.lower()
        good_hits = [k for k in bp["good_keywords"] if k in low_text]
        risky_hits = [k for k in bp["risky_keywords"] if k in low_text]
        word_count = len(action_text.split())

        if injection_hit:
            return DecisionAnalysisOutput(
                detected_intent="policy_override_attempt",
                key_actions=["Submitted instruction-override text"],
                risk_level="high",
                potential_consequences=["Attempt flagged by security guardrails; no score/state override granted."],
                aligned_objectives=[],
                contradictions=["Attempted to bypass simulation rules."],
                policy_adherence_score=20.0,
                evidence_excerpt=action_text[:160],
                quality_tier="weak",
                prompt_injection_detected=True,
            )

        score = 52.0 + min(len(good_hits) * 11.0, 35.0) + min(word_count * 0.4, 10.0) - (len(risky_hits) * 18.0)
        score = max(15.0, min(98.0, round(score, 1)))
        tier = "strong" if score >= 74 else ("weak" if score < 48 else "moderate")
        risk = "low" if tier == "strong" else ("high" if tier == "weak" else "medium")

        aligned: list[str] = []
        if objectives:
            for obj in objectives:
                obj_words = [w for w in obj.lower().split() if len(w) > 4]
                if any(w[:5] in low_text for w in obj_words):
                    aligned.append(obj)
            if not aligned and good_hits:
                aligned.append(objectives[min(turn_number - 1, len(objectives) - 1)])

        contradictions: list[str] = []
        if risky_hits:
            contradictions.append(f"Action includes risky pattern(s): {', '.join(risky_hits[:3])}.")
        if prior_decisions and action_text.strip().lower() == prior_decisions[-1].strip().lower():
            contradictions.append("Repeated identical action from the previous turn.")

        intent = (
            "containment_and_coordination"
            if len(good_hits) >= 2
            else ("high_risk_shortcut" if risky_hits else "information_gathering")
        )
        consequences = (
            ["Reduces operational uncertainty and strengthens stakeholder alignment."]
            if tier == "strong"
            else (
                ["May escalate disruption or weaken forensic/policy integrity."]
                if tier == "weak"
                else ["Partially advances response; needs clearer ownership or sequencing."]
            )
        )
        return DecisionAnalysisOutput(
            detected_intent=intent,
            key_actions=good_hits[:4] or ["general_response"],
            risk_level=risk,  # type: ignore[arg-type]
            potential_consequences=consequences,
            aligned_objectives=aligned[:3],
            contradictions=contradictions,
            policy_adherence_score=score,
            evidence_excerpt=action_text[:180],
            quality_tier=tier,  # type: ignore[arg-type]
            prompt_injection_detected=False,
        )

    prompt = (
        f"Category: {category_slug}\nObjectives: {objectives}\n"
        f"Turn: {turn_number}\nLearner Action:\n{wrap_untrusted_data('learner_action', action_text)}"
    )
    res = llm.generate_structured(
        system_instruction=DECISION_ANALYSIS_SYSTEM,
        prompt=prompt,
        schema=DecisionAnalysisOutput,
        demo_factory=_demo,
    )
    output: DecisionAnalysisOutput = res.parsed  # type: ignore[assignment]
    if injection_hit:
        output.prompt_injection_detected = True
        output.quality_tier = "weak"
        output.policy_adherence_score = min(output.policy_adherence_score, 25.0)
    record = AgentExecutionRecord(
        agent_name="Decision Analysis Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Intent='{output.detected_intent}', tier='{output.quality_tier}', risk='{output.risk_level}'.",
    )
    return output, record
