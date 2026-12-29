"""Scenario marketplace, categories, templates, and autonomous generation endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.entities import Scenario, ScenarioTemplate, SimulationCategory, User
from app.schemas.common import MessageResponse
from app.schemas.scenarios import (
    CategoryOut,
    ScenarioDetailOut,
    ScenarioGenerateRequest,
    ScenarioRegenerateRequest,
    ScenarioSummaryOut,
    TemplateOut,
)
from app.services.auth_service import get_current_user, get_user_roles
from app.services.simulation_service import generate_and_persist_scenario, regenerate_scenario

router = APIRouter(prefix="/scenarios", tags=["Scenarios"])


def _to_summary(s: Scenario) -> ScenarioSummaryOut:
    return ScenarioSummaryOut(
        id=s.id,
        category_id=s.category_id,
        category_slug=s.category.slug if s.category else "",
        category_name=s.category.name if s.category else "",
        title=s.title,
        subtitle=s.subtitle,
        description=s.description,
        industry=s.industry,
        difficulty=s.difficulty,
        estimated_minutes=s.estimated_minutes,
        max_turns=s.max_turns,
        learning_objectives=s.learning_objectives,
        generation_mode=s.generation_mode,
        approval_status=s.approval_status,
        is_public=s.is_public,
        is_featured=s.is_featured,
        version=s.version,
        character_count=len(s.characters),
        safety_disclaimer=s.safety_disclaimer,
        created_at=s.created_at,
    )


def _to_detail(s: Scenario) -> ScenarioDetailOut:
    base = _to_summary(s).model_dump()
    return ScenarioDetailOut(
        **base,
        constraints=s.constraints,
        initial_environment=s.initial_environment,
        success_conditions=s.success_conditions,
        failure_conditions=s.failure_conditions,
        branching_blueprint=s.branching_blueprint,
        validation_summary=s.validation_summary,
        characters=s.characters,
    )


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryOut]:
    cats = db.query(SimulationCategory).filter(SimulationCategory.is_active.is_(True)).order_by(SimulationCategory.sort_order.asc()).all()
    results: list[CategoryOut] = []
    for c in cats:
        count = db.query(Scenario).filter(Scenario.category_id == c.id, Scenario.is_public.is_(True)).count()
        results.append(CategoryOut(**{k: getattr(c, k) for k in ("id", "slug", "name", "description", "icon_name", "default_difficulty", "safety_disclaimer", "is_active", "sort_order")}, scenario_count=count))
    return results


@router.get("/templates", response_model=list[TemplateOut])
def list_templates(category_slug: str | None = None, db: Session = Depends(get_db)) -> list[TemplateOut]:
    q = db.query(ScenarioTemplate)
    if category_slug:
        cat = db.query(SimulationCategory).filter(SimulationCategory.slug == category_slug).first()
        if cat:
            q = q.filter(ScenarioTemplate.category_id == cat.id)
    return q.all()


@router.get("", response_model=list[ScenarioSummaryOut])
def list_scenarios(
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=80),
    difficulty: str | None = Query(default=None, max_length=30),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScenarioSummaryOut]:
    roles = get_user_roles(db, user)
    q = db.query(Scenario)
    if not any(r in roles for r in ("admin", "trainer")):
        q = q.filter(or_(Scenario.is_public.is_(True), Scenario.creator_id == user.id))
    if category and category != "all":
        cat = db.query(SimulationCategory).filter(SimulationCategory.slug == category).first()
        if cat:
            q = q.filter(Scenario.category_id == cat.id)
        else:
            return []
    if difficulty and difficulty != "all":
        q = q.filter(Scenario.difficulty == difficulty)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(Scenario.title.ilike(term), Scenario.description.ilike(term), Scenario.industry.ilike(term)))
    items = q.order_by(Scenario.is_featured.desc(), Scenario.created_at.desc()).limit(100).all()
    return [_to_summary(s) for s in items]


@router.post("/generate", response_model=ScenarioDetailOut, status_code=status.HTTP_201_CREATED)
def generate_scenario(
    payload: ScenarioGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScenarioDetailOut:
    scenario = generate_and_persist_scenario(db, creator=user, request_data=payload.model_dump())
    return _to_detail(scenario)


@router.get("/{scenario_id}", response_model=ScenarioDetailOut)
def get_scenario(
    scenario_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScenarioDetailOut:
    s = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if s is None:
        raise NotFoundError("Scenario not found.")
    roles = get_user_roles(db, user)
    if not s.is_public and s.creator_id != user.id and not any(r in roles for r in ("admin", "trainer")):
        raise ForbiddenError("You do not have access to this private scenario.")
    return _to_detail(s)


@router.post("/{scenario_id}/regenerate", response_model=ScenarioDetailOut)
def regen_scenario(
    scenario_id: str,
    payload: ScenarioRegenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScenarioDetailOut:
    s = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if s is None:
        raise NotFoundError("Scenario not found.")
    updated = regenerate_scenario(db, scenario=s, user=user, feedback=payload.feedback, difficulty=payload.difficulty)
    return _to_detail(updated)


@router.delete("/{scenario_id}", response_model=MessageResponse)
def delete_scenario(
    scenario_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    s = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if s is None:
        raise NotFoundError("Scenario not found.")
    roles = get_user_roles(db, user)
    if s.creator_id != user.id and "admin" not in roles:
        raise ForbiddenError("Only the creator or an administrator can delete this scenario.")
    db.delete(s)
    db.commit()
    return MessageResponse(message="Scenario deleted successfully.")
