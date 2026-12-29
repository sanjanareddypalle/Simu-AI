"""Core orchestration service connecting FastAPI endpoints, LangGraph workflows, and SQLAlchemy."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.agents.domain_catalog import get_blueprint
from app.agents.feedback_report import run_feedback_report_agent
from app.agents.memory import persist_turn_memory
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, PolicyViolationError
from app.core.security import (
    hash_action_fingerprint,
    moderate_content,
    redact_sensitive_data,
    sanitize_user_input,
)
from app.evaluation.scoring import validate_state_transition
from app.models.entities import (
    AgentCheckpoint,
    AgentExecutionLog,
    DifficultyHistory,
    EnvironmentState,
    FeedbackReport,
    PerformanceEvaluation,
    Scenario,
    ScenarioCharacter,
    ScenarioEvent,
    SimulationCategory,
    SimulationMessage,
    SimulationOutcome,
    SimulationSession,
    User,
    UserDecision,
)
from app.services.llm_service import get_llm_service
from app.workflows.scenario_workflow import execute_scenario_generation
from app.workflows.simulation_workflow import SimulationTurnState, execute_simulation_turn


def _persist_agent_logs(
    db: Session,
    *,
    logs: list[dict[str, Any]],
    session_id: str | None,
    scenario_id: str | None,
    turn_number: int,
    generation_mode: str,
) -> None:
    for entry in logs:
        db.add(
            AgentExecutionLog(
                session_id=session_id,
                scenario_id=scenario_id,
                workflow_name=entry.get("workflow_name", "interactive_simulation"),
                agent_name=entry.get("agent_name", "Agent"),
                turn_number=turn_number,
                status=entry.get("status", "completed"),
                duration_ms=int(entry.get("duration_ms", 0)),
                retry_count=int(entry.get("retry_count", 0)),
                validation_passed=bool(entry.get("validation_passed", True)),
                tokens_input=int(entry.get("tokens_input", 0)),
                tokens_output=int(entry.get("tokens_output", 0)),
                tool_calls=entry.get("tool_calls", []),
                summary=redact_sensitive_data(str(entry.get("summary", ""))),
                sanitized_error=(
                    redact_sensitive_data(str(entry["sanitized_error"]))
                    if entry.get("sanitized_error")
                    else None
                ),
                generation_mode=generation_mode,
            )
        )


def generate_and_persist_scenario(
    db: Session, *, creator: User, request_data: dict[str, Any]
) -> Scenario:
    slug = request_data.get("category_slug", "cybersecurity-incident-response")
    category = db.query(SimulationCategory).filter(SimulationCategory.slug == slug).first()
    if category is None:
        raise NotFoundError(f"Simulation category '{slug}' not found.")

    context_text = f"{request_data.get('title', '')} {request_data.get('context', '')} {request_data.get('constraints', '')}"
    safe, _ = moderate_content(context_text)
    if not safe:
        raise PolicyViolationError("Scenario request contains disallowed unsafe operational instructions.")

    llm = get_llm_service()
    result_state = execute_scenario_generation(llm=llm, db=db, request_data=request_data)
    plan = result_state["scenario_plan"]
    chars = result_state["characters"]
    env = result_state["environment"]
    validation = result_state["validation_result"]

    scenario = Scenario(
        category_id=category.id,
        creator_id=creator.id,
        template_id=request_data.get("template_id"),
        title=plan["title"],
        subtitle=plan.get("subtitle", ""),
        description=plan["description"],
        industry=plan.get("industry", "Enterprise Technology"),
        difficulty=plan.get("difficulty", "Intermediate"),
        estimated_minutes=int(plan.get("estimated_minutes", 20)),
        max_turns=int(plan.get("max_turns", 8)),
        learning_objectives=plan.get("learning_objectives", []),
        constraints=plan.get("constraints", ""),
        initial_environment=env,
        success_conditions=plan.get("success_conditions", []),
        failure_conditions=plan.get("failure_conditions", []),
        branching_blueprint=plan.get("branching_blueprint", []),
        evaluation_criteria=plan.get("evaluation_criteria", {}),
        generation_mode=result_state.get("generation_mode", llm.mode),
        approval_status="approved",
        is_public=False,
        is_featured=False,
        version=1,
        validation_summary=validation,
        safety_disclaimer=category.safety_disclaimer,
    )
    db.add(scenario)
    db.flush()

    for c in chars:
        db.add(
            ScenarioCharacter(
                scenario_id=scenario.id,
                character_key=c["character_key"],
                name=c["name"],
                role=c["role"],
                personality=c.get("personality", ""),
                knowledge_scope=c.get("knowledge_scope", ""),
                emotional_state=c.get("emotional_state", "composed"),
                objectives=c.get("objectives", []),
                communication_style=c.get("communication_style", "professional"),
                relationship_to_learner=c.get("relationship_to_learner", "colleague"),
                avatar_color=c.get("avatar_color", "#3B82F6"),
            )
        )

    _persist_agent_logs(
        db,
        logs=result_state.get("agent_executions", []),
        session_id=None,
        scenario_id=scenario.id,
        turn_number=0,
        generation_mode=scenario.generation_mode,
    )
    db.commit()
    db.refresh(scenario)
    return scenario


def regenerate_scenario(
    db: Session, *, scenario: Scenario, user: User, feedback: str, difficulty: str | None = None
) -> Scenario:
    if scenario.creator_id and scenario.creator_id != user.id:
        raise ForbiddenError("You can only regenerate scenarios you created.")
    req = {
        "category_slug": scenario.category.slug if scenario.category else "cybersecurity-incident-response",
        "title": scenario.title,
        "industry": scenario.industry,
        "difficulty": difficulty or scenario.difficulty,
        "learning_objectives": scenario.learning_objectives,
        "num_characters": max(2, len(scenario.characters) or 4),
        "estimated_minutes": scenario.estimated_minutes,
        "max_turns": scenario.max_turns,
        "context": feedback,
        "constraints": scenario.constraints,
    }
    llm = get_llm_service()
    result = execute_scenario_generation(llm=llm, db=db, request_data=req)
    plan = result["scenario_plan"]
    scenario.description = plan["description"]
    scenario.difficulty = plan["difficulty"]
    scenario.initial_environment = result["environment"]
    scenario.validation_summary = result["validation_result"]
    scenario.version += 1
    scenario.generation_mode = result.get("generation_mode", llm.mode)
    _persist_agent_logs(
        db,
        logs=result.get("agent_executions", []),
        session_id=None,
        scenario_id=scenario.id,
        turn_number=0,
        generation_mode=scenario.generation_mode,
    )
    db.commit()
    db.refresh(scenario)
    return scenario


def start_simulation_session(
    db: Session, *, user: User, scenario_id: str, adaptive_enabled: bool = True, difficulty_override: str | None = None
) -> SimulationSession:
    scenario = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if scenario is None:
        raise NotFoundError("Scenario not found.")

    llm = get_llm_service()
    bp = get_blueprint(scenario.category.slug if scenario.category else "cybersecurity-incident-response")
    char_states = {c.character_key: c.emotional_state for c in scenario.characters}
    session = SimulationSession(
        user_id=user.id,
        scenario_id=scenario.id,
        status="active",
        current_difficulty=difficulty_override or scenario.difficulty,
        adaptive_enabled=adaptive_enabled and user.adaptive_difficulty_enabled,
        current_turn=0,
        max_turns=scenario.max_turns,
        completed_objectives=[],
        character_states=char_states,
        active_branch="baseline",
        outcome_status="in_progress",
        generation_mode=llm.mode,
    )
    db.add(session)
    db.flush()

    db.add(EnvironmentState(session_id=session.id, turn_number=0, variables=dict(scenario.initial_environment or {}), summary="Initial simulation state initialized."))
    db.add(
        ScenarioEvent(
            session_id=session.id,
            turn_number=0,
            event_type="kickoff",
            severity="info",
            title="Simulation Initiated",
            description=f"{scenario.title} is now active. Review your stakeholder briefings and submit your first decision.",
            state_delta={},
        )
    )
    db.add(
        SimulationMessage(
            session_id=session.id,
            turn_number=0,
            sender_type="narrator",
            character_key=None,
            sender_name="SimuVerse Briefing",
            sender_role="Scenario Narrator",
            content=bp.get("opening") or scenario.description,
            emotional_tone="neutral",
            suggested_actions=[],
        )
    )
    if scenario.characters:
        lead = scenario.characters[0]
        db.add(
            SimulationMessage(
                session_id=session.id,
                turn_number=0,
                sender_type="character",
                character_key=lead.character_key,
                sender_name=lead.name,
                sender_role=lead.role,
                content=f"Glad you're here. I've reviewed the initial alerts for '{scenario.title}'. How should we prioritize our first response steps and stakeholder updates?",
                emotional_tone=lead.emotional_state,
                suggested_actions=[
                    "Gather verified evidence and confirm current scope before disrupting operations.",
                    "Coordinate immediate containment steps with key technical owners.",
                    "Escalate status to leadership and align on communication timing.",
                ],
            )
        )
    db.add(
        AgentCheckpoint(
            session_id=session.id,
            workflow_name="interactive_simulation",
            turn_number=0,
            state_snapshot={"difficulty": session.current_difficulty, "branch": "baseline", "completed_objectives": []},
            is_valid=True,
        )
    )
    db.commit()
    db.refresh(session)
    return session


def get_owned_session(
    db: Session, *, session_id: str, user: User, allow_privileged: bool = False, roles: list[str] | None = None
) -> SimulationSession:
    session = db.query(SimulationSession).filter(SimulationSession.id == session_id).first()
    if session is None:
        raise NotFoundError("Simulation session not found.")
    if session.user_id != user.id:
        if allow_privileged and roles and any(r in roles for r in ("admin", "trainer")):
            return session
        raise ForbiddenError("You do not have access to this simulation session.")
    return session


def process_simulation_turn(
    db: Session,
    *,
    session: SimulationSession,
    user: User,
    raw_action_text: str,
    target_character_key: str | None = None,
    request_hint: bool = False,
) -> dict[str, Any]:
    if session.status == "completed":
        raise ConflictError("This simulation session is already completed.")
    if session.status == "paused":
        raise ConflictError("Resume the paused simulation before submitting an action.")

    action_text = sanitize_user_input(raw_action_text, max_length=3000)
    if not action_text:
        raise PolicyViolationError("Action message cannot be empty.")

    safe, _ = moderate_content(action_text)
    if not safe:
        raise PolicyViolationError("Action was blocked by content safety moderation.")

    next_turn = session.current_turn + 1
    fingerprint = hash_action_fingerprint(session.id, action_text, 0)
    if session.last_action_fingerprint == fingerprint:
        raise ConflictError("Duplicate action detected. Please submit a new decision.")

    scenario = session.scenario
    category_slug = scenario.category.slug if scenario.category else "cybersecurity-incident-response"
    latest_env = db.query(EnvironmentState).filter(EnvironmentState.session_id == session.id).order_by(EnvironmentState.turn_number.desc()).first()
    current_env = dict(latest_env.variables) if latest_env else dict(scenario.initial_environment or {})

    prior_decisions_rows = db.query(UserDecision).filter(UserDecision.session_id == session.id).order_by(UserDecision.turn_number.asc()).all()
    prior_evals = db.query(PerformanceEvaluation).filter(PerformanceEvaluation.session_id == session.id).order_by(PerformanceEvaluation.turn_number.asc()).all()
    diff_rows = db.query(DifficultyHistory).filter(DifficultyHistory.session_id == session.id).order_by(DifficultyHistory.turn_number.desc()).all()
    turns_since_change = (session.current_turn - diff_rows[0].turn_number) if diff_rows else next_turn

    char_dicts = [
        {
            "character_key": c.character_key,
            "name": c.name,
            "role": c.role,
            "personality": c.personality,
            "knowledge_scope": c.knowledge_scope,
            "emotional_state": session.character_states.get(c.character_key, c.emotional_state),
            "objectives": c.objectives,
            "communication_style": c.communication_style,
            "relationship_to_learner": c.relationship_to_learner,
            "avatar_color": c.avatar_color,
        }
        for c in scenario.characters
    ]

    llm = get_llm_service()
    workflow_state: SimulationTurnState = {
        "user_id": user.id,
        "session_id": session.id,
        "scenario_id": scenario.id,
        "scenario_title": scenario.title,
        "category_slug": category_slug,
        "learning_objectives": list(scenario.learning_objectives or []),
        "completed_objectives": list(session.completed_objectives or []),
        "current_difficulty": session.current_difficulty,
        "adaptive_enabled": session.adaptive_enabled,
        "current_turn": next_turn,
        "max_turns": session.max_turns,
        "turns_since_last_difficulty_change": turns_since_change,
        "characters": char_dicts,
        "environment": current_env,
        "active_branch": session.active_branch,
        "action_text": action_text,
        "target_character_key": target_character_key,
        "explicit_hint_requested": request_hint,
        "prior_decisions": [d.action_text for d in prior_decisions_rows],
        "prior_scores": [float(e.overall_score) for e in prior_evals],
        "decision_records": [{"turn_number": d.turn_number, "action_text": d.action_text, "turn_score": d.turn_score, "consequences_summary": d.consequences_summary} for d in prior_decisions_rows],
        "difficulty_history": [{"turn_number": r.turn_number, "previous_difficulty": r.previous_difficulty, "new_difficulty": r.new_difficulty, "reason": r.reason} for r in reversed(diff_rows)],
    }

    result = execute_simulation_turn(llm=llm, db=db, state=workflow_state)

    learner_msg = SimulationMessage(
        session_id=session.id, turn_number=next_turn, sender_type="learner",
        character_key=target_character_key, sender_name=user.full_name, sender_role="Participant",
        content=action_text, emotional_tone="neutral", suggested_actions=[],
    )
    db.add(learner_msg)

    decision_out = result["decision_analysis"]
    env_out = result["env_update"]
    char_out = result["character_interaction"]
    outcome_out = result["outcome"]
    eval_out = result["evaluation"]
    diff_out = result["difficulty_adjustment"]

    created_messages: list[SimulationMessage] = [learner_msg]
    char_states = dict(session.character_states or {})
    suggestions = char_out.get("suggested_actions", [])
    char_msgs = char_out.get("messages", [])
    for idx, cm in enumerate(char_msgs):
        msg = SimulationMessage(
            session_id=session.id, turn_number=next_turn, sender_type="character",
            character_key=cm.get("character_key"), sender_name=cm.get("sender_name", "Stakeholder"),
            sender_role=cm.get("sender_role", ""), content=cm.get("content", ""),
            emotional_tone=cm.get("emotional_tone", "focused"),
            suggested_actions=suggestions if idx == len(char_msgs) - 1 else [],
        )
        db.add(msg)
        created_messages.append(msg)
        if cm.get("character_key"):
            char_states[cm["character_key"]] = cm.get("updated_emotional_state", "focused")

    db.add(UserDecision(
        session_id=session.id, turn_number=next_turn, action_text=action_text,
        target_character_key=target_character_key, detected_intent=decision_out.get("detected_intent", "general_response"),
        risk_level=decision_out.get("risk_level", "low"), objective_alignment=decision_out.get("aligned_objectives", []),
        contradictions=decision_out.get("contradictions", []), consequences_summary=outcome_out.get("outcome_description", ""),
        branch_transition=outcome_out.get("branch_name", "baseline"), turn_score=float(eval_out.get("overall_score", 0.0)),
        analysis_json=decision_out,
    ))
    db.add(EnvironmentState(session_id=session.id, turn_number=next_turn, variables=env_out["updated_variables"], summary=env_out.get("summary", "")))

    created_events: list[ScenarioEvent] = []
    for ev in env_out.get("new_events", []):
        ev_obj = ScenarioEvent(
            session_id=session.id, turn_number=next_turn, event_type=ev.get("event_type", "update"),
            severity=ev.get("severity", "info"), title=ev.get("title", "Simulation Event"),
            description=ev.get("description", ""), state_delta=ev.get("state_delta", {}),
        )
        db.add(ev_obj)
        created_events.append(ev_obj)

    db.add(SimulationOutcome(
        session_id=session.id, turn_number=next_turn, branch_name=outcome_out.get("branch_name", "baseline"),
        outcome_type=outcome_out.get("outcome_type", "intermediate"), title=outcome_out.get("outcome_title", "Outcome Updated"),
        description=outcome_out.get("outcome_description", ""), impact_score=float(outcome_out.get("impact_score", 0.0)),
        is_recovery_opportunity=bool(outcome_out.get("is_recovery_opportunity", False)),
    ))

    is_completed = bool(result.get("scenario_completed", False))
    db.add(PerformanceEvaluation(
        session_id=session.id, turn_number=next_turn, overall_score=float(eval_out["overall_score"]),
        dimension_scores=eval_out["dimension_scores"], dimension_weights=eval_out["dimension_weights"],
        strengths=eval_out.get("strengths", []), weaknesses=eval_out.get("weaknesses", []),
        evidence_references=eval_out.get("evidence_references", []), is_final=is_completed,
    ))

    if diff_out.get("changed") or diff_out.get("hint_triggered"):
        db.add(DifficultyHistory(
            session_id=session.id, turn_number=next_turn, previous_difficulty=diff_out["previous_difficulty"],
            new_difficulty=diff_out["new_difficulty"], reason=diff_out["reason"],
            rolling_score=float(diff_out["rolling_score"]), hint_triggered=bool(diff_out.get("hint_triggered", False)),
        ))

    persist_turn_memory(
        db=db, user_id=user.id, session_id=session.id, turn_number=next_turn, action_text=action_text,
        outcome_title=outcome_out.get("outcome_title", "Update"), turn_score=float(eval_out["overall_score"]),
        difficulty=diff_out["new_difficulty"], character_updates=char_msgs,
    )

    session.current_turn = next_turn
    session.current_difficulty = diff_out["new_difficulty"]
    session.completed_objectives = result.get("completed_objectives", session.completed_objectives)
    session.character_states = char_states
    session.active_branch = outcome_out.get("branch_name", session.active_branch)
    session.latest_score = float(eval_out["overall_score"])
    session.total_tokens_used += int(result.get("tokens_total", 0))
    session.last_action_fingerprint = fingerprint
    session.generation_mode = result.get("generation_mode", llm.mode)
    if diff_out.get("optional_hint"):
        session.last_hint = diff_out["optional_hint"]

    if is_completed:
        session.status = "completed"
        session.outcome_status = outcome_out.get("branch_name", "completed")
        session.completed_at = datetime.now(UTC)
        _persist_feedback_report(db, session=session, user=user, report_dict=result.get("final_report"), eval_dict=eval_out)

    db.add(AgentCheckpoint(
        session_id=session.id, workflow_name="interactive_simulation", turn_number=next_turn,
        state_snapshot={"difficulty": session.current_difficulty, "branch": session.active_branch, "completed_objectives": session.completed_objectives, "latest_score": session.latest_score, "completed": is_completed},
        is_valid=bool(result.get("validation_result", {}).get("is_valid", True)),
    ))
    _persist_agent_logs(db, logs=result.get("agent_executions", []), session_id=session.id, scenario_id=scenario.id, turn_number=next_turn, generation_mode=session.generation_mode)
    db.commit()
    for m in created_messages:
        db.refresh(m)
    for e in created_events:
        db.refresh(e)

    return {
        "session_id": session.id, "turn_number": next_turn, "status": session.status,
        "current_difficulty": session.current_difficulty, "active_branch": session.active_branch,
        "outcome_status": session.outcome_status, "latest_score": session.latest_score,
        "completed_objectives": session.completed_objectives, "new_messages": created_messages,
        "new_events": created_events, "environment": env_out["updated_variables"],
        "environment_summary": env_out.get("summary", ""),
        "difficulty_change": diff_out if (diff_out.get("changed") or diff_out.get("hint_triggered")) else None,
        "last_hint": session.last_hint, "completed": is_completed,
        "agent_executions": result.get("agent_executions", []), "generation_mode": session.generation_mode,
    }


def _persist_feedback_report(
    db: Session, *, session: SimulationSession, user: User, report_dict: dict[str, Any] | None, eval_dict: dict[str, Any] | None
) -> FeedbackReport:
    existing = db.query(FeedbackReport).filter(FeedbackReport.session_id == session.id).first()
    if existing is not None:
        return existing

    scenario = session.scenario
    evals = db.query(PerformanceEvaluation).filter(PerformanceEvaluation.session_id == session.id).all()
    avg_score = round(sum(float(e.overall_score) for e in evals) / len(evals), 2) if evals else float((eval_dict or {}).get("overall_score", 0.0))
    dim_scores = (eval_dict or {}).get("dimension_scores") or (evals[-1].dimension_scores if evals else {})
    dim_weights = (eval_dict or {}).get("dimension_weights") or (evals[-1].dimension_weights if evals else {})

    if report_dict is None:
        llm = get_llm_service()
        decisions = [{"turn_number": d.turn_number, "action_text": d.action_text, "turn_score": d.turn_score, "consequences_summary": d.consequences_summary} for d in db.query(UserDecision).filter(UserDecision.session_id == session.id).all()]
        diff_prog = [{"turn_number": r.turn_number, "previous_difficulty": r.previous_difficulty, "new_difficulty": r.new_difficulty, "reason": r.reason} for r in db.query(DifficultyHistory).filter(DifficultyHistory.session_id == session.id).all()]
        rep_out, rec = run_feedback_report_agent(
            llm=llm, scenario_title=scenario.title, category_slug=scenario.category.slug if scenario.category else "general",
            overall_score=avg_score, dimension_scores=dim_scores, decisions=decisions,
            completed_objectives=list(session.completed_objectives or []), all_objectives=list(scenario.learning_objectives or []),
            difficulty_progression=diff_prog, active_branch=session.active_branch,
        )
        report_dict = rep_out.model_dump()
        _persist_agent_logs(db, logs=[rec.model_dump()], session_id=session.id, scenario_id=scenario.id, turn_number=session.current_turn, generation_mode=session.generation_mode)

    payload = {
        "scenario_title": scenario.title, "learner_name": user.full_name, "active_branch": session.active_branch,
        "generation_mode": session.generation_mode, "overall_score": avg_score, "turns_completed": session.current_turn,
        "objectives_met": len(session.completed_objectives or []), "objectives_total": len(scenario.learning_objectives or []),
        "final_difficulty": session.current_difficulty, "dimension_scores": dim_scores, "dimension_weights": dim_weights,
        **report_dict,
    }
    report = FeedbackReport(
        session_id=session.id, overall_score=avg_score, executive_summary=report_dict["executive_summary"],
        good_decisions=report_dict.get("good_decisions", []), poor_decisions=report_dict.get("poor_decisions", []),
        alternative_approaches=report_dict.get("alternative_approaches", []), missed_opportunities=report_dict.get("missed_opportunities", []),
        improvement_plan=report_dict.get("improvement_plan", []), recommended_simulations=report_dict.get("recommended_simulations", []),
        report_payload=payload,
    )
    db.add(report)
    db.flush()
    return report


def complete_simulation_session(db: Session, *, session: SimulationSession, user: User) -> SimulationSession:
    if not validate_state_transition(session.status, "completed"):
        raise ConflictError(f"Cannot complete simulation from status '{session.status}'.")
    if session.status != "completed":
        session.status = "completed"
        session.completed_at = datetime.now(UTC)
        if session.outcome_status == "in_progress":
            session.outcome_status = session.active_branch
        latest_eval = db.query(PerformanceEvaluation).filter(PerformanceEvaluation.session_id == session.id).order_by(PerformanceEvaluation.turn_number.desc()).first()
        eval_dict = {"overall_score": latest_eval.overall_score, "dimension_scores": latest_eval.dimension_scores, "dimension_weights": latest_eval.dimension_weights} if latest_eval else {"overall_score": 0.0, "dimension_scores": {}, "dimension_weights": {}}
        _persist_feedback_report(db, session=session, user=user, report_dict=None, eval_dict=eval_dict)
        db.commit()
        db.refresh(session)
    return session


def serialize_session_detail(db: Session, session: SimulationSession) -> dict[str, Any]:
    scenario = session.scenario
    latest_env = db.query(EnvironmentState).filter(EnvironmentState.session_id == session.id).order_by(EnvironmentState.turn_number.desc()).first()
    chars = [
        {
            "id": c.id, "character_key": c.character_key, "name": c.name, "role": c.role,
            "personality": c.personality, "emotional_state": session.character_states.get(c.character_key, c.emotional_state),
            "objectives": c.objectives, "communication_style": c.communication_style,
            "relationship_to_learner": c.relationship_to_learner, "avatar_color": c.avatar_color,
        }
        for c in scenario.characters
    ]
    return {
        "id": session.id, "scenario_id": scenario.id, "scenario_title": scenario.title,
        "category_slug": scenario.category.slug if scenario.category else "",
        "category_name": scenario.category.name if scenario.category else "",
        "safety_disclaimer": scenario.safety_disclaimer, "status": session.status,
        "current_difficulty": session.current_difficulty, "adaptive_enabled": session.adaptive_enabled,
        "current_turn": session.current_turn, "max_turns": session.max_turns,
        "learning_objectives": scenario.learning_objectives, "completed_objectives": session.completed_objectives,
        "active_branch": session.active_branch, "outcome_status": session.outcome_status,
        "latest_score": session.latest_score, "total_tokens_used": session.total_tokens_used,
        "last_hint": session.last_hint, "generation_mode": session.generation_mode,
        "characters": chars, "environment": latest_env.variables if latest_env else (scenario.initial_environment or {}),
        "environment_summary": latest_env.summary if latest_env else "Initial state.",
        "messages": session.messages, "events": session.events, "decisions": session.decisions, "outcomes": session.outcomes,
        "started_at": session.started_at, "paused_at": session.paused_at, "completed_at": session.completed_at,
    }
