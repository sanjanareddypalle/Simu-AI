"""Interactive simulation lifecycle and SSE streaming endpoints (/api/v1/simulations)."""

import json
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from app.core.database import get_db
from app.core.exceptions import ConflictError
from app.models.entities import ScenarioEvent, SimulationSession, User
from app.schemas.simulations import (
    EventOut,
    MessageOut,
    SimulationActionRequest,
    SimulationActionResponse,
    SimulationSessionOut,
    SimulationStartRequest,
)
from app.services.auth_service import get_current_user, get_user_roles
from app.services.simulation_service import (
    complete_simulation_session,
    get_owned_session,
    process_simulation_turn,
    serialize_session_detail,
    start_simulation_session,
)

router = APIRouter(prefix="/simulations", tags=["Simulations"])


@router.get("", response_model=list[dict[str, Any]])
def list_my_simulations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    sessions = (
        db.query(SimulationSession)
        .filter(SimulationSession.user_id == user.id)
        .order_by(SimulationSession.updated_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": s.id,
            "scenario_id": s.scenario_id,
            "scenario_title": s.scenario.title if s.scenario else "",
            "category_name": s.scenario.category.name if s.scenario and s.scenario.category else "",
            "category_slug": s.scenario.category.slug if s.scenario and s.scenario.category else "",
            "status": s.status,
            "current_difficulty": s.current_difficulty,
            "current_turn": s.current_turn,
            "max_turns": s.max_turns,
            "active_branch": s.active_branch,
            "latest_score": s.latest_score,
            "generation_mode": s.generation_mode,
            "started_at": s.started_at.isoformat(),
            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
        }
        for s in sessions
    ]


@router.post("/start", response_model=SimulationSessionOut, status_code=status.HTTP_201_CREATED)
def start_simulation(
    payload: SimulationStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationSessionOut:
    session = start_simulation_session(
        db,
        user=user,
        scenario_id=payload.scenario_id,
        adaptive_enabled=payload.adaptive_enabled,
        difficulty_override=payload.difficulty_override,
    )
    return SimulationSessionOut(**serialize_session_detail(db, session))


@router.get("/{session_id}", response_model=SimulationSessionOut)
def get_simulation(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationSessionOut:
    roles = get_user_roles(db, user)
    session = get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    return SimulationSessionOut(**serialize_session_detail(db, session))


@router.post("/{session_id}/action", response_model=SimulationActionResponse)
def submit_action(
    session_id: str,
    payload: SimulationActionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationActionResponse:
    session = get_owned_session(db, session_id=session_id, user=user)
    res = process_simulation_turn(
        db,
        session=session,
        user=user,
        raw_action_text=payload.action_text,
        target_character_key=payload.target_character_key,
        request_hint=payload.request_hint,
    )
    return SimulationActionResponse(**res)


@router.post("/{session_id}/action/stream")
def stream_action(
    session_id: str,
    payload: SimulationActionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventSourceResponse:
    """Server-Sent Events endpoint streaming agent execution updates and turn results."""
    session = get_owned_session(db, session_id=session_id, user=user)

    def event_generator():
        yield {"event": "status", "data": json.dumps({"stage": "orchestrating", "message": "Multi-agent workflow running..."})}
        try:
            res = process_simulation_turn(
                db,
                session=session,
                user=user,
                raw_action_text=payload.action_text,
                target_character_key=payload.target_character_key,
                request_hint=payload.request_hint,
            )
            for agent_rec in res["agent_executions"]:
                yield {"event": "agent", "data": json.dumps(agent_rec)}
            serialized = {
                **res,
                "new_messages": [MessageOut.model_validate(m).model_dump(mode="json") for m in res["new_messages"]],
                "new_events": [EventOut.model_validate(e).model_dump(mode="json") for e in res["new_events"]],
            }
            yield {"event": "complete", "data": json.dumps(serialized)}
        except Exception as exc:  # noqa: BLE001
            yield {"event": "error", "data": json.dumps({"message": str(exc)})}

    return EventSourceResponse(event_generator())


@router.post("/{session_id}/pause", response_model=SimulationSessionOut)
def pause_simulation(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationSessionOut:
    session = get_owned_session(db, session_id=session_id, user=user)
    if session.status == "completed":
        raise ConflictError("Completed simulations cannot be paused.")
    session.status = "paused"
    session.paused_at = datetime.now(UTC)
    db.commit()
    db.refresh(session)
    return SimulationSessionOut(**serialize_session_detail(db, session))


@router.post("/{session_id}/resume", response_model=SimulationSessionOut)
def resume_simulation(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationSessionOut:
    session = get_owned_session(db, session_id=session_id, user=user)
    if session.status == "completed":
        raise ConflictError("Completed simulations cannot be resumed.")
    session.status = "active"
    session.paused_at = None
    db.commit()
    db.refresh(session)
    return SimulationSessionOut(**serialize_session_detail(db, session))


@router.post("/{session_id}/complete", response_model=SimulationSessionOut)
def complete_simulation(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimulationSessionOut:
    session = get_owned_session(db, session_id=session_id, user=user)
    session = complete_simulation_session(db, session=session, user=user)
    return SimulationSessionOut(**serialize_session_detail(db, session))


@router.get("/{session_id}/history", response_model=list[MessageOut])
def get_history(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MessageOut]:
    roles = get_user_roles(db, user)
    session = get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    return [MessageOut.model_validate(m) for m in session.messages]


@router.get("/{session_id}/events", response_model=list[EventOut])
def get_events(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventOut]:
    roles = get_user_roles(db, user)
    session = get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    events = db.query(ScenarioEvent).filter(ScenarioEvent.session_id == session.id).order_by(ScenarioEvent.turn_number.asc()).all()
    return [EventOut.model_validate(e) for e in events]
