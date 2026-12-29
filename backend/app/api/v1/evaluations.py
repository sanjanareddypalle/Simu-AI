"""Evaluation, feedback debrief, and downloadable PDF/JSON report endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.entities import DifficultyHistory, FeedbackReport, PerformanceEvaluation, User
from app.schemas.evaluations import EvaluationOut, FeedbackReportOut
from app.services.auth_service import get_current_user, get_user_roles
from app.services.report_service import build_pdf_report
from app.services.simulation_service import complete_simulation_session, get_owned_session

router = APIRouter(prefix="/evaluations", tags=["Evaluations & Reports"])


@router.get("/{session_id}", response_model=dict[str, Any])
def get_evaluations(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    roles = get_user_roles(db, user)
    session = get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    evals = (
        db.query(PerformanceEvaluation)
        .filter(PerformanceEvaluation.session_id == session.id)
        .order_by(PerformanceEvaluation.turn_number.asc())
        .all()
    )
    diffs = (
        db.query(DifficultyHistory)
        .filter(DifficultyHistory.session_id == session.id)
        .order_by(DifficultyHistory.turn_number.asc())
        .all()
    )
    return {
        "session_id": session.id,
        "overall_average": round(sum(float(e.overall_score) for e in evals) / len(evals), 2) if evals else 0.0,
        "evaluations": [EvaluationOut.model_validate(e).model_dump(mode="json") for e in evals],
        "difficulty_history": [
            {
                "turn_number": d.turn_number,
                "previous_difficulty": d.previous_difficulty,
                "new_difficulty": d.new_difficulty,
                "reason": d.reason,
                "rolling_score": d.rolling_score,
                "hint_triggered": d.hint_triggered,
            }
            for d in diffs
        ],
    }


@router.get("/{session_id}/feedback", response_model=FeedbackReportOut)
def get_feedback(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackReportOut:
    roles = get_user_roles(db, user)
    session = get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    report = db.query(FeedbackReport).filter(FeedbackReport.session_id == session.id).first()
    if report is None:
        if session.status == "completed":
            raise NotFoundError("Feedback report not yet available.")
        complete_simulation_session(db, session=session, user=user)
        report = db.query(FeedbackReport).filter(FeedbackReport.session_id == session.id).first()
    if report is None:
        raise NotFoundError("Feedback report could not be generated.")
    return FeedbackReportOut.model_validate(report)


@router.get("/{session_id}/report")
def download_report(
    session_id: str,
    format: str = Query(default="json", pattern="^(json|pdf)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    roles = get_user_roles(db, user)
    session = get_owned_session(db, session_id=session_id, user=user, allow_privileged=True, roles=roles)
    report = db.query(FeedbackReport).filter(FeedbackReport.session_id == session.id).first()
    if report is None:
        complete_simulation_session(db, session=session, user=user)
        report = db.query(FeedbackReport).filter(FeedbackReport.session_id == session.id).first()
    if report is None:
        raise NotFoundError("Report not available.")

    payload = {
        **report.report_payload,
        "disclaimer": report.disclaimer,
        "session_id": session.id,
        "generated_at": report.created_at.isoformat(),
    }
    if format == "pdf":
        pdf_bytes = build_pdf_report(payload)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="simuverse-report-{session.id[:8]}.pdf"'},
        )
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": f'attachment; filename="simuverse-report-{session.id[:8]}.json"'},
    )
