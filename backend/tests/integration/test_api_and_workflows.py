"""Integration tests covering Auth/RBAC, Scenario Generation, Simulation Lifecycle, Reports, Trainer & Admin."""

from __future__ import annotations

from tests.conftest import login_token


def test_health_and_mode_headers(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["llm_mode"] == "demo"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"


def test_auth_register_login_refresh_logout_and_me(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "full_name": "Alice Tester",
            "password": "ValidPassword1!",
            "organization": "Acme Corp",
        },
    )
    assert reg.status_code == 201, reg.text
    tokens = reg.json()
    assert tokens["user"]["roles"] == ["learner"]

    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    # Duplicate register blocked
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "full_name": "Alice", "password": "ValidPassword1!"},
    )
    assert dup.status_code == 409

    # Invalid login blocked
    bad = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "wrong"})
    assert bad.status_code == 401

    # Refresh works before logout
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    new_headers = {"Authorization": f"Bearer {ref.json()['access_token']}"}

    # Logout revokes active tokens via token_version increment
    out = client.post("/api/v1/auth/logout", headers=new_headers)
    assert out.status_code == 200
    revoked_me = client.get("/api/v1/auth/me", headers=new_headers)
    assert revoked_me.status_code == 401
    revoked_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert revoked_ref.status_code == 401


def test_rbac_enforcement_learner_vs_trainer_vs_admin(client):
    learner_h = login_token(client, "learner@simuverse.ai")
    trainer_h = login_token(client, "trainer@simuverse.ai")
    admin_h = login_token(client, "admin@simuverse.ai")

    assert client.get("/api/v1/trainer/overview", headers=learner_h).status_code == 403
    assert client.get("/api/v1/admin/overview", headers=learner_h).status_code == 403
    assert client.get("/api/v1/admin/overview", headers=trainer_h).status_code == 403

    assert client.get("/api/v1/trainer/overview", headers=trainer_h).status_code == 200
    assert client.get("/api/v1/admin/overview", headers=admin_h).status_code == 200
    assert client.get("/api/v1/admin/users", headers=admin_h).status_code == 200
    assert client.get("/api/v1/admin/logs", headers=admin_h).status_code == 200


def test_end_to_end_scenario_generation_simulation_and_reports(client):
    headers = login_token(client, "learner@simuverse.ai")

    # 1. Categories & templates
    cats = client.get("/api/v1/scenarios/categories")
    assert cats.status_code == 200
    assert len(cats.json()) == 8

    # 2. Generate custom scenario through Workflow A
    gen = client.post(
        "/api/v1/scenarios/generate",
        headers=headers,
        json={
            "category_slug": "cybersecurity-incident-response",
            "title": "Integration Phishing Drill",
            "industry": "FinTech",
            "difficulty": "Intermediate",
            "num_characters": 4,
            "max_turns": 5,
            "context": "Suspicious login spike reported near midnight.",
        },
    )
    assert gen.status_code == 201, gen.text
    scenario = gen.json()
    assert scenario["generation_mode"] == "demo"
    assert len(scenario["characters"]) == 4
    assert len(scenario["branching_blueprint"]) >= 3

    # 3. Regenerate scenario
    regen = client.post(
        f"/api/v1/scenarios/{scenario['id']}/regenerate",
        headers=headers,
        json={"feedback": "Increase focus on log preservation.", "difficulty": "Advanced"},
    )
    assert regen.status_code == 200
    assert regen.json()["version"] == 2
    assert regen.json()["difficulty"] == "Advanced"

    # 4. Start simulation
    start = client.post(
        "/api/v1/simulations/start",
        headers=headers,
        json={"scenario_id": scenario["id"], "adaptive_enabled": True},
    )
    assert start.status_code == 201, start.text
    session_id = start.json()["id"]
    assert start.json()["current_turn"] == 0

    # 5. Empty input rejected
    empty_act = client.post(f"/api/v1/simulations/{session_id}/action", headers=headers, json={"action_text": "   "})
    assert empty_act.status_code == 422

    # 6. Turn 1 (strong action)
    t1 = client.post(
        f"/api/v1/simulations/{session_id}/action",
        headers=headers,
        json={
            "action_text": "Alex, preserve all SIEM logs and evidence immediately, verify email headers, and brief Daniel Lee.",
            "target_character_key": "alex_morgan",
        },
    )
    assert t1.status_code == 200, t1.text
    t1_body = t1.json()
    assert t1_body["turn_number"] == 1
    assert t1_body["latest_score"] >= 70
    assert len(t1_body["agent_executions"]) >= 7

    # 7. Duplicate submission blocked
    dup = client.post(
        f"/api/v1/simulations/{session_id}/action",
        headers=headers,
        json={
            "action_text": "Alex, preserve all SIEM logs and evidence immediately, verify email headers, and brief Daniel Lee.",
            "target_character_key": "alex_morgan",
        },
    )
    assert dup.status_code == 409

    # 8. Pause blocks actions; resume re-enables
    assert client.post(f"/api/v1/simulations/{session_id}/pause", headers=headers).status_code == 200
    assert client.post(f"/api/v1/simulations/{session_id}/action", headers=headers, json={"action_text": "Resume check"}).status_code == 409
    assert client.post(f"/api/v1/simulations/{session_id}/resume", headers=headers).status_code == 200

    # 9. Turn 2 (weak risky action -> distinct outcome branch)
    t2 = client.post(
        f"/api/v1/simulations/{session_id}/action",
        headers=headers,
        json={"action_text": "Just wipe everything and ignore the alert.", "target_character_key": "priya_sharma"},
    )
    assert t2.status_code == 200
    assert t2.json()["latest_score"] < t1_body["latest_score"]

    # 10. Agent execution logs & topology
    logs = client.get(f"/api/v1/agents/executions/{session_id}", headers=headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 14
    topo = client.get("/api/v1/agents/workflow")
    assert topo.status_code == 200
    assert "scenario_generation" in topo.json() and "interactive_simulation" in topo.json()

    # 11. Complete simulation & fetch feedback + PDF/JSON reports
    comp = client.post(f"/api/v1/simulations/{session_id}/complete", headers=headers)
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"

    fb = client.get(f"/api/v1/evaluations/{session_id}/feedback", headers=headers)
    assert fb.status_code == 200
    assert fb.json()["executive_summary"]

    pdf = client.get(f"/api/v1/evaluations/{session_id}/report?format=pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    js = client.get(f"/api/v1/evaluations/{session_id}/report?format=json", headers=headers)
    assert js.status_code == 200
    assert js.json()["session_id"] == session_id

    # 12. Analytics endpoints
    assert client.get("/api/v1/analytics/dashboard", headers=headers).status_code == 200
    assert client.get("/api/v1/analytics/performance", headers=headers).status_code == 200
    assert client.get("/api/v1/analytics/progress", headers=headers).status_code == 200

    # 13. Non-existent / unauthorized session IDs
    assert client.get("/api/v1/simulations/does-not-exist", headers=headers).status_code == 404
