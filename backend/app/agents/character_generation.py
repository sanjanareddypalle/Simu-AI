"""Agent 3: Character Generation Agent — creates distinct virtual stakeholders."""

from __future__ import annotations

import time

from app.agents.domain_catalog import get_blueprint
from app.prompts.templates import CHARACTER_GEN_SYSTEM
from app.schemas.agents import (
    AgentExecutionRecord,
    CharacterGenerationOutput,
    CharacterProfile,
)
from app.services.llm_service import GeminiLLMService


def run_character_generation_agent(
    *,
    llm: GeminiLLMService,
    category_slug: str,
    scenario_title: str,
    num_characters: int = 4,
    revision_feedback: str = "",
) -> tuple[CharacterGenerationOutput, AgentExecutionRecord]:
    started = time.perf_counter()
    bp = get_blueprint(category_slug)
    desired = max(2, min(6, int(num_characters)))

    def _demo() -> CharacterGenerationOutput:
        base_chars = [CharacterProfile.model_validate(c) for c in bp["characters"]]
        extras = [
            CharacterProfile(
                character_key="compliance_officer",
                name="Olivia Grant",
                role="Compliance Officer",
                personality="Thorough, documentation-minded",
                knowledge_scope="Audit trails, regulatory reporting timelines",
                emotional_state="composed",
                objectives=["Ensure decisions are auditable"],
                communication_style="precise",
                relationship_to_learner="advisor",
                avatar_color="#6366F1",
            ),
            CharacterProfile(
                character_key="exec_sponsor",
                name="David Park",
                role="Executive Sponsor",
                personality="Outcome-oriented, concise",
                knowledge_scope="Strategic priorities, board expectations",
                emotional_state="attentive",
                objectives=["Protect customer confidence"],
                communication_style="executive",
                relationship_to_learner="sponsor",
                avatar_color="#EC4899",
            ),
        ]
        pool = base_chars + extras
        return CharacterGenerationOutput(characters=pool[:desired])

    prompt = (
        f"Scenario: {scenario_title}\nCategory: {category_slug}\n"
        f"Generate exactly {desired} distinct stakeholders.\n"
        f"Revision feedback: {revision_feedback}"
    )
    res = llm.generate_structured(
        system_instruction=CHARACTER_GEN_SYSTEM,
        prompt=prompt,
        schema=CharacterGenerationOutput,
        demo_factory=_demo,
    )
    output: CharacterGenerationOutput = res.parsed  # type: ignore[assignment]
    record = AgentExecutionRecord(
        agent_name="Character Generation Agent",
        workflow_name="scenario_generation",
        status="completed",
        duration_ms=int((time.perf_counter() - started) * 1000) or res.duration_ms,
        retry_count=res.retries_used,
        validation_passed=True,
        tokens_input=res.tokens_input,
        tokens_output=res.tokens_output,
        summary=f"Generated {len(output.characters)} distinct character persona(s).",
    )
    return output, record
