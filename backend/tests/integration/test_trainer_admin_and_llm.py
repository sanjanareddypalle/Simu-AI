"""Integration tests for trainer/admin workflows, profile management, SSE, and mocked Gemini SDK."""

from __future__ import annotations

from unittest.mock import MagicMock

from pydantic import BaseModel

from app.services.llm_service import GeminiLLMService
from tests.conftest import login_token


class _SampleSchema(BaseModel):
    answer: str
    score: int


def test_trainer_and_admin_mutations(client):
    trainer_h = login_token(client, "trainer@simuverse.ai")
    admin_h = login_token(client, "admin@simuverse.ai")
    learner_h = login_token(client, "learner@simuverse.ai")

    # Trainer creates rubric and assignment
    rub = client.post(
        "/api/v1/trainer/rubrics",
        headers=trainer_h,
        json={
            "name": "Cybersecurity Triage Rubric",
            "description": "Custom rubric for phishing response",
            "criteria": [
                {"key": "decision_making", "label": "Decision Making", "weight": 0.4},
                {"key": "communication", "label": "Communication", "weight": 0.6},
            ],
        },
    )
    assert rub.status_code == 201, rub.text

    overview = client.get("/api/v1/trainer/overview", headers=trainer_h).json()
    assert overview["total_learners"] >= 3
    scenario_id = overview["scenarios"][0]["id"]
    learner_id = next(u["id"] for u in overview["learners"] if u["email"] == "learner@simuverse.ai")

    assign = client.post(
        "/api/v1/trainer/assignments",
        headers=trainer_h,
        json={"scenario_id": scenario_id, "assigned_to_user_id": learner_id, "rubric_id": rub.json()["id"], "notes": "Complete by Friday"},
    )
    assert assign.status_code == 201

    appr = client.patch(
        f"/api/v1/trainer/scenarios/{scenario_id}/approval",
        headers=trainer_h,
        json={"approval_status": "approved", "notes": "Verified safe"},
    )
    assert appr.status_code == 200

    # Admin updates platform setting & checks categories/logs
    setting = client.put(
        "/api/v1/admin/settings/demo_notice",
        headers=admin_h,
        json={"value_json": {"enabled": True}, "description": "Display demo banner", "is_public": True},
    )
    assert setting.status_code == 200
    assert any(s["key"] == "demo_notice" for s in client.get("/api/v1/admin/settings", headers=admin_h).json())

    cats = client.get("/api/v1/scenarios/categories").json()
    cat_upd = client.patch(
        f"/api/v1/admin/categories/{cats[0]['id']}",
        headers=admin_h,
        json={"default_difficulty": "Intermediate"},
    )
    assert cat_upd.status_code == 200

    # Learner checks templates, scenarios search/filter, profile patch, agent status
    assert len(client.get("/api/v1/scenarios/templates").json()) >= 5
    filtered = client.get("/api/v1/scenarios?search=Midnight&difficulty=Intermediate", headers=learner_h)
    assert filtered.status_code == 200
    assert any("Midnight" in s["title"] for s in filtered.json())

    prof = client.patch(
        "/api/v1/auth/me",
        headers=learner_h,
        json={"organization": "Northstar Cyber Ops", "preferred_theme": "light"},
    )
    assert prof.status_code == 200
    assert prof.json()["preferred_theme"] == "light"

    ag = client.get("/api/v1/agents/status", headers=learner_h)
    assert ag.status_code == 200
    assert ag.json()["llm_mode"] == "demo"
    assert len(ag.json()["mcp_readonly_tools"]) >= 5


def test_simulation_history_events_evals_and_delete(client):
    h = login_token(client, "learner@simuverse.ai")
    sims = client.get("/api/v1/simulations", headers=h).json()
    assert len(sims) >= 1
    sid = sims[0]["id"]
    assert client.get(f"/api/v1/simulations/{sid}/history", headers=h).status_code == 200
    assert client.get(f"/api/v1/simulations/{sid}/events", headers=h).status_code == 200
    ev = client.get(f"/api/v1/evaluations/{sid}", headers=h)
    assert ev.status_code == 200
    assert ev.json()["overall_average"] > 0

    # Private scenario create + delete
    sc = client.post(
        "/api/v1/scenarios/generate",
        headers=h,
        json={"category_slug": "business-decision-making", "title": "Temp Delete Scenario", "num_characters": 3},
    ).json()
    assert client.delete(f"/api/v1/scenarios/{sc['id']}", headers=h).status_code == 200
    assert client.get(f"/api/v1/scenarios/{sc['id']}", headers=h).status_code == 404


def test_gemini_llm_service_mocked_live_success_and_fallback():
    svc = GeminiLLMService(api_key="fake-test-key", model="gemini-test-model")
    assert svc.mode == "live"

    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.text = '{"answer": "verified", "score": 92}'
    mock_usage = MagicMock()
    mock_usage.prompt_token_count = 40
    mock_usage.candidates_token_count = 15
    mock_resp.usage_metadata = mock_usage
    mock_client.models.generate_content.return_value = mock_resp
    svc._client = mock_client

    res = svc.generate_structured(
        system_instruction="test",
        prompt="hello",
        schema=_SampleSchema,
        demo_factory=lambda: _SampleSchema(answer="demo", score=50),
    )
    assert res.mode == "live"
    assert res.parsed.answer == "verified"
    assert res.tokens_input == 40 and res.tokens_output == 15

    # Simulate provider outage -> safe graceful fallback to demo mode
    mock_client.models.generate_content.side_effect = RuntimeError("429 quota exceeded")
    svc.max_retries = 1
    fb = svc.generate_structured(
        system_instruction="test",
        prompt="hello",
        schema=_SampleSchema,
        demo_factory=lambda: _SampleSchema(answer="demo", score=50),
    )
    assert fb.mode == "demo"
    assert fb.parsed.answer == "demo"

    # Streaming fallback test in demo mode
    demo_svc = GeminiLLMService(api_key="", model="")
    chunks = list(demo_svc.stream_text(system_instruction="s", prompt="p", fallback_text="One two three four five six"))
    assert "".join(chunks).strip() == "One two three four five six"
