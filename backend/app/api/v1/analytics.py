"""Analytics and dashboard KPI endpoints (/api/v1/analytics)."""

from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.evaluation.scoring import competency_label
from app.models.entities import PerformanceEvaluation, Scenario, SimulationSession, User
from app.schemas.evaluations import DashboardAnalyticsOut
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardAnalyticsOut)
def get_dashboard_analytics(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardAnalyticsOut:
    settings = get_settings()
    sessions = (
        db.query(SimulationSession)
        .filter(SimulationSession.user_id == user.id)
        .order_by(SimulationSession.started_at.desc())
        .all()
    )
    total = len(sessions)
    completed = [s for s in sessions if s.status == "completed"]
    active = [s for s in sessions if s.status in ("active", "paused")]
    scores = [float(s.latest_score) for s in sessions if s.latest_score is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    comp_rate = round((len(completed) / total) * 100, 1) if total else 0.0

    recent_activity = [
        {
            "id": s.id,
            "scenario_title": s.scenario.title if s.scenario else "Simulation",
            "category_name": s.scenario.category.name if s.scenario and s.scenario.category else "",
            "status": s.status,
            "difficulty": s.current_difficulty,
            "score": s.latest_score,
            "branch": s.active_branch,
            "updated_at": s.updated_at.isoformat(),
        }
        for s in sessions[:6]
    ]

    trends = [
        {
            "label": (s.scenario.title[:18] + "...") if (s.scenario and len(s.scenario.title) > 18) else (s.scenario.title if s.scenario else f"Run {i+1}"),
            "score": float(s.latest_score or 0.0),
            "turn_count": s.current_turn,
            "date": s.started_at.strftime("%b %d"),
        }
        for i, s in enumerate(reversed(sessions[:10]))
        if s.latest_score is not None
    ]

    cat_map: dict[str, list[float]] = defaultdict(list)
    for s in sessions:
        if s.scenario and s.scenario.category and s.latest_score is not None:
            cat_map[s.scenario.category.name].append(float(s.latest_score))
    cat_breakdown = [
        {"category": k, "avg_score": round(sum(v) / len(v), 1), "runs": len(v)}
        for k, v in cat_map.items()
    ]

    featured = (
        db.query(Scenario)
        .filter(Scenario.is_public.is_(True))
        .order_by(Scenario.is_featured.desc(), Scenario.created_at.desc())
        .limit(4)
        .all()
    )
    recs = [
        {
            "id": sc.id,
            "title": sc.title,
            "category_name": sc.category.name if sc.category else "",
            "category_slug": sc.category.slug if sc.category else "",
            "difficulty": sc.difficulty,
            "estimated_minutes": sc.estimated_minutes,
        }
        for sc in featured
    ]

    return DashboardAnalyticsOut(
        total_simulations=total,
        completed_simulations=len(completed),
        active_simulations=len(active),
        average_score=avg_score,
        current_competency_level=competency_label(avg_score) if scores else "Unassessed",
        completion_rate=comp_rate,
        recent_activity=recent_activity,
        recommended_scenarios=recs,
        performance_trends=trends,
        category_breakdown=cat_breakdown,
        generation_mode=settings.llm_mode,
    )


@router.get("/performance", response_model=dict[str, Any])
def get_performance_analytics(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sessions = db.query(SimulationSession).filter(SimulationSession.user_id == user.id).all()
    session_ids = [s.id for s in sessions]
    if not session_ids:
        return {"dimension_averages": [], "score_history": [], "branch_distribution": []}

    evals = (
        db.query(PerformanceEvaluation)
        .filter(PerformanceEvaluation.session_id.in_(session_ids))
        .order_by(PerformanceEvaluation.created_at.asc())
        .all()
    )
    dim_buckets: dict[str, list[float]] = defaultdict(list)
    for ev in evals:
        for dim, val in (ev.dimension_scores or {}).items():
            dim_buckets[dim].append(float(val))

    dim_avg = [
        {"dimension": k.replace("_", " ").title(), "score": round(sum(v) / len(v), 1)}
        for k, v in dim_buckets.items()
    ]
    score_hist = [
        {"index": i + 1, "score": float(ev.overall_score), "turn": ev.turn_number, "date": ev.created_at.strftime("%b %d")}
        for i, ev in enumerate(evals[-25:])
    ]
    branch_counts: dict[str, int] = defaultdict(int)
    for s in sessions:
        branch_counts[s.active_branch] += 1
    branch_dist = [{"branch": k.replace("_", " ").title(), "count": v} for k, v in branch_counts.items()]

    return {
        "dimension_averages": dim_avg,
        "score_history": score_hist,
        "branch_distribution": branch_dist,
    }


@router.get("/progress", response_model=dict[str, Any])
def get_progress_analytics(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sessions = db.query(SimulationSession).filter(SimulationSession.user_id == user.id).order_by(SimulationSession.started_at.asc()).all()
    total_objectives = 0
    done_objectives = 0
    for s in sessions:
        total_objectives += len(s.scenario.learning_objectives or []) if s.scenario else 0
        done_objectives += len(s.completed_objectives or [])
    return {
        "total_objectives_attempted": total_objectives,
        "total_objectives_completed": done_objectives,
        "objective_mastery_pct": round((done_objectives / total_objectives) * 100, 1) if total_objectives else 0.0,
        "sessions_by_difficulty": {
            level: sum(1 for s in sessions if s.current_difficulty == level)
            for level in ("Beginner", "Intermediate", "Advanced", "Expert")
        },
        "total_tokens_used": sum(s.total_tokens_used for s in sessions),
    }
