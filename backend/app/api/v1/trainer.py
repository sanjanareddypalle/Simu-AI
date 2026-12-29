"""Trainer Portal endpoints (/api/v1/trainer) — RBAC: trainer or admin."""

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.entities import (
    EvaluationRubric,
    Scenario,
    SimulationSession,
    TrainingAssignment,
    User,
)
from app.schemas.admin import AssignmentCreateRequest, ScenarioApprovalRequest
from app.schemas.evaluations import RubricCreateRequest, RubricOut
from app.services.auth_service import log_audit, require_roles

router = APIRouter(prefix="/trainer", tags=["Trainer Portal"])


@router.get("/overview", response_model=dict[str, Any])
def trainer_overview(
    _user: User = Depends(require_roles("trainer", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    learners = db.query(User).all()
    sessions = db.query(SimulationSession).all()
    completed = [s for s in sessions if s.status == "completed"]
    avg_score = db.query(func.avg(SimulationSession.latest_score)).filter(SimulationSession.latest_score.isnot(None)).scalar() or 0.0
    assignments = db.query(TrainingAssignment).order_by(TrainingAssignment.created_at.desc()).limit(50).all()
    scenarios = db.query(Scenario).order_by(Scenario.created_at.desc()).limit(50).all()
    rubrics = db.query(EvaluationRubric).order_by(EvaluationRubric.created_at.desc()).all()

    return {
        "total_learners": len(learners),
        "total_sessions": len(sessions),
        "completed_sessions": len(completed),
        "group_average_score": round(float(avg_score), 1),
        "pending_approvals": sum(1 for s in scenarios if s.approval_status == "pending_review"),
        "learners": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "sessions_count": sum(1 for s in sessions if s.user_id == u.id),
                "completed_count": sum(1 for s in completed if s.user_id == u.id),
                "avg_score": round(
                    sum(float(s.latest_score) for s in sessions if s.user_id == u.id and s.latest_score is not None)
                    / max(1, sum(1 for s in sessions if s.user_id == u.id and s.latest_score is not None)),
                    1,
                )
                if any(s.user_id == u.id and s.latest_score is not None for s in sessions)
                else 0.0,
            }
            for u in learners
        ],
        "scenarios": [
            {
                "id": sc.id,
                "title": sc.title,
                "category_name": sc.category.name if sc.category else "",
                "difficulty": sc.difficulty,
                "approval_status": sc.approval_status,
                "is_public": sc.is_public,
                "generation_mode": sc.generation_mode,
            }
            for sc in scenarios
        ],
        "assignments": [
            {
                "id": a.id,
                "scenario_id": a.scenario_id,
                "assigned_to_user_id": a.assigned_to_user_id,
                "status": a.status,
                "notes": a.notes,
                "created_at": a.created_at.isoformat(),
            }
            for a in assignments
        ],
        "rubrics": [RubricOut.model_validate(r).model_dump(mode="json") for r in rubrics],
    }


@router.post("/rubrics", response_model=RubricOut, status_code=status.HTTP_201_CREATED)
def create_rubric(
    payload: RubricCreateRequest,
    user: User = Depends(require_roles("trainer", "admin")),
    db: Session = Depends(get_db),
) -> RubricOut:
    rubric = EvaluationRubric(
        category_id=payload.category_id,
        name=payload.name,
        description=payload.description,
        criteria=payload.criteria,
        is_default=False,
        created_by=user.id,
    )
    db.add(rubric)
    log_audit(db, user_id=user.id, action="rubric.create", resource_type="rubric", details={"name": payload.name})
    db.commit()
    db.refresh(rubric)
    return RubricOut.model_validate(rubric)


@router.post("/assignments", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: AssignmentCreateRequest,
    user: User = Depends(require_roles("trainer", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if db.query(Scenario).filter(Scenario.id == payload.scenario_id).first() is None:
        raise NotFoundError("Scenario not found.")
    if db.query(User).filter(User.id == payload.assigned_to_user_id).first() is None:
        raise NotFoundError("Target learner not found.")
    assignment = TrainingAssignment(
        scenario_id=payload.scenario_id,
        assigned_to_user_id=payload.assigned_to_user_id,
        assigned_by_user_id=user.id,
        rubric_id=payload.rubric_id,
        due_date=payload.due_date,
        notes=payload.notes,
        status="assigned",
    )
    db.add(assignment)
    log_audit(db, user_id=user.id, action="assignment.create", resource_type="assignment", resource_id=payload.scenario_id)
    db.commit()
    db.refresh(assignment)
    return {"id": assignment.id, "status": assignment.status, "scenario_id": assignment.scenario_id, "assigned_to_user_id": assignment.assigned_to_user_id}


@router.patch("/scenarios/{scenario_id}/approval", response_model=dict[str, Any])
def update_scenario_approval(
    scenario_id: str,
    payload: ScenarioApprovalRequest,
    user: User = Depends(require_roles("trainer", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sc = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if sc is None:
        raise NotFoundError("Scenario not found.")
    sc.approval_status = payload.approval_status
    if payload.approval_status == "approved":
        sc.is_public = True
    log_audit(db, user_id=user.id, action="scenario.approval", resource_type="scenario", resource_id=sc.id, details={"status": payload.approval_status})
    db.commit()
    return {"id": sc.id, "approval_status": sc.approval_status, "is_public": sc.is_public}
