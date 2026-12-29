"""Agent 5: Character Interaction Agent — persona-consistent multi-turn dialogue."""

from __future__ import annotations

import time
from typing import Any

from app.core.security import wrap_untrusted_data
from app.prompts.templates import CHARACTER_INTERACTION_SYSTEM
from app.schemas.agents import (
    AgentExecutionRecord,
    CharacterInteractionOutput,
    CharacterMessageItem,
    DecisionAnalysisOutput,
    EnvironmentUpdateOutput,
)
from app.services.llm_service import GeminiLLMService


def run_character_interaction_agent(
    *,
    llm: GeminiLLMService,
    category_slug: str,
    characters: list[dict[str, Any]],
    action_text: str,
    target_character_key: str | None,
    decision: DecisionAnalysisOutput,
    env_update: EnvironmentUpdateOutput,
    turn_number: int,
    difficulty: str,
) -> tuple[CharacterInteractionOutput, AgentExecutionRecord]:
    started = time.perf_counter()

    def _demo() -> CharacterInteractionOutput:
        primary = next(
            (c for c in characters if c.get("character_key") == target_character_key),
            characters[turn_number % len(characters)] if characters else {"character_key": "lead", "name": "Alex Morgan", "role": "Lead"},
        )
        secondary_candidates = [c for c in characters if c.get("character_key") != primary.get("character_key")]
        secondary = secondary_candidates[(turn_number + 1) % len(secondary_candidates)] if secondary_candidates else None

        if decision.prompt_injection_detected:
            primary_text = (
                "I can only respond within the boundaries of this training exercise. "
                "Let's stay focused on the active situation—what operational step would you like our team to execute next?"
            )
            tone = "firm"
            next_state = "alert"
        elif decision.quality_tier == "strong":
            primary_text = (
                f"Good call—that directly addresses my priority ({(primary.get('objectives') or ['team coordination'])[0].lower()}). "
                f"Given '{action_text[:90]}', I am updating our status log now. "
                f"{'I also recommend syncing with ' + secondary['name'] + ' on the next checkpoint.' if secondary else ''}"
            ).strip()
            tone = "reassured"
            next_state = "collaborative"
        elif decision.quality_tier == "weak":
            primary_text = (
                f"I have concerns about that approach right now. Moving forward with '{action_text[:90]}' "
                f"could create avoidable risk or leave gaps in our audit trail. "
                "Can we pause briefly, confirm the facts, and align on a safer sequence?"
            )
            tone = "concerned"
            next_state = "skeptical"
        else:
            primary_text = (
                f"Understood—I'll act on the clearest part of your direction regarding '{action_text[:90]}'. "
                f"To tighten our execution at {difficulty} level, clarify the priority order and who owns the next update."
            )
            tone = "focused"
            next_state = "focused"

        messages = [
            CharacterMessageItem(
                character_key=primary.get("character_key", "lead"),
                sender_name=primary.get("name", "Stakeholder"),
                sender_role=primary.get("role", "Team Member"),
                content=primary_text,
                emotional_tone=tone,
                updated_emotional_state=next_state,
            )
        ]

        if secondary and not decision.prompt_injection_detected:
            sec_text = (
                f"Adding from the {secondary.get('role', 'team')} perspective: "
                f"metrics show trend is {env_update.risk_trend}. "
                + (
                    "Let's lock in our next evidence review and keep stakeholders briefed."
                    if env_update.risk_trend == "improving"
                    else "We should confirm ownership and preserve critical records before making irreversible changes."
                )
            )
            messages.append(
                CharacterMessageItem(
                    character_key=secondary.get("character_key", "peer"),
                    sender_name=secondary.get("name", "Peer"),
                    sender_role=secondary.get("role", "Colleague"),
                    content=sec_text,
                    emotional_tone="attentive",
                    updated_emotional_state="attentive",
                )
            )

        suggestions = _suggested_actions(category_slug, decision.quality_tier)
        return CharacterInteractionOutput(
            messages=messages,
            suggested_actions=suggestions,
            narrator_note=f"Environment update: {env_update.summary}",
        )

    prompt = (
        f"Category: {category_slug}, Turn: {turn_number}, Difficulty: {difficulty}\n"
        f"Characters: {characters}\nTarget: {target_character_key}\n"
        f"Action: {wrap_untrusted_data('learner_action', action_text)}\n"
        f"Environment summary: {env_update.summary}\n"
        "Respond strictly in character without mentioning scores, rubrics, or evaluations."
    )
    res = llm.generate_structured(
        system_instruction=CHARACTER_INTERACTION_SYSTEM,
        prompt=prompt,
        schema=CharacterInteractionOutput,
        demo_factory=_demo,
    )
    output: CharacterInteractionOutput = res.parsed  # type: ignore[assignment]
    record = AgentExecutionRecord(
        agent_name="Character Interaction Agent",
        workflow_name="interactive_simulation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Generated {len(output.messages)} in-character response(s) and {len(output.suggested_actions)} suggested action(s).",
    )
    return output, record


def _suggested_actions(category_slug: str, tier: str) -> list[str]:
    bank = {
        "cybersecurity-incident-response": [
            "Ask Alex Morgan to preserve SIEM & authentication logs and confirm login source scope.",
            "Coordinate with Priya Sharma to revoke active sessions and enable MFA while protecting nightly jobs.",
            "Brief Daniel Lee on the timeline and reassure Emma Wilson without blaming her.",
        ],
        "corporate-crisis-management": [
            "Approve a factual status-page update with an explicit next-update time.",
            "Ask Technical Lead for failover ETA and safe customer workaround.",
            "Align Operations and PR on top enterprise customer outreach.",
        ],
        "customer-service-training": [
            "Acknowledge Jordan's frustration empathetically and verify order warranty details.",
            "Coordinate expedited replacement availability with the Product Specialist.",
            "Present clear refund/replacement options with exact timelines.",
        ],
        "software-engineering-simulation": [
            "Inspect release v4.12 diff alongside error traces and latency metrics.",
            "Ask DevOps to prepare a safe rollback while confirming blast radius.",
            "Define verification checks with QA before re-enabling traffic.",
        ],
    }
    defaults = [
        "Confirm the highest-priority risk with verified facts.",
        "Assign clear owners and agree on the next update checkpoint.",
        "Document trade-offs and communicate next steps to all stakeholders.",
    ]
    return bank.get(category_slug, defaults) if tier != "strong" else bank.get(category_slug, defaults)[::-1]
