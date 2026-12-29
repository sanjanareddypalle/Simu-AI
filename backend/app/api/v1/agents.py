"""Agent monitoring and LangGraph topology endpoints (/api/v1/agents)."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.entities import AgentExecutionLog, SimulationSession, User
from app.services.auth_service import get_current_user, get_user_roles
from app.services.simulation_service import get_owned_session
from app.tools.simulation_tools import list_mcp_tool_manifest
from app.workflows.simulation_workflow import get_workflow_topology

router = APIRouter(prefix="/agents", tags=["Agent Monitoring"])


@router.get("/status", response_model=dict[str, Any])
def get_agent_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    roles = get_user_roles(db, user)
    is_priv = any(r in roles for r in ("admin", "trainer"))
    q = db.query(AgentExecutionLog)
    if not is_priv:
        owned_ids = [s.id for s in db.query(SimulationSession.id).filter(SimulationSession.user_id == user.id).all()]
        q = q.filter(AgentExecutionLog.session_id.in_(owned_ids)) if owned_ids else q.filter(False)

    total_runs = q.count()
    failed_runs = q.filter(AgentExecutionLog.validation_passed.is_(False)).count()
    total_tokens = q.with_entities(func.coalesce(func.sum(AgentExecutionLog.tokens_input + AgentExecutionLog.tokens_output), 0)).scalar() or 0
    avg_duration = q.with_entities(func.coalesce(func.avg(AgentExecutionLog.duration_ms), 0)).scalar() or 0

    recent_logs = q.order_by(AgentExecutionLog.created_at.desc()).limit(30).all()
    return {
        "llm_mode": settings.llm_mode,
        "gemini_model": settings.gemini_model or "deterministic-demo-engine",
        "max_agent_retries": settings.max_agent_retries,
        "total_executions": total_runs,
        "validation_failures": failed_runs,
        "total_tokens": int(total_tokens),
        "avg_duration_ms": round(float(avg_duration), 1),
        "mcp_readonly_tools": list_mcp_tool_manifest(),
        "recent_executions": [
            {
                "id": log.id,
                "session_id": log.session_id,
                "workflow_name": log.workflow_name,
                "agent_name": log.agent_name,
                "turn_number": log.turn_number,
                "status": log.status,
                "duration_ms": log.duration_ms,
                "retry_count": log.retry_count,
                "validation_passed": log.validation_passed,
                "tokens_input": log.tokens_input,
                "tokens_output": log.tokens_output,
                "tool_calls": log.tool_calls,
                "summary": log.summary,
                "sanitized_error": log.sanitized_error,
                "generation_mode": log.generation_mode,
                "created_at": log.created_at.isoformat(),
            }
            for log in recent_logs
        ],
    }


@router.get("/executions/{session_id}", response_model=list[dict[str, Any]])
def get_session_executions(
    session_id: str,
    limit: int = Query(default=100, ge=1, le=300),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    roles = get_user_roles(db, user)
    get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    logs = (
        db.query(AgentExecutionLog)
        .filter(AgentExecutionLog.session_id == session_id)
        .order_by(AgentExecutionLog.turn_number.asc(), AgentExecutionLog.created_at.asc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": log.id,
            "workflow_name": log.workflow_name,
            "agent_name": log.agent_name,
            "turn_number": log.turn_number,
            "status": log.status,
            "duration_ms": log.duration_ms,
            "retry_count": log.retry_count,
            "validation_passed": log.validation_passed,
            "tokens_input": log.tokens_input,
            "tokens_output": log.tokens_output,
            "tool_calls": log.tool_calls,
            "summary": log.summary,
            "sanitized_error": log.sanitized_error,
            "generation_mode": log.generation_mode,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/workflow", response_model=dict[str, Any])
def get_workflow() -> dict[str, Any]:
    return get_workflow_topology()
