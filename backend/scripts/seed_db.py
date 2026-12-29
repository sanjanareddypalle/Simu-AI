"""Idempotent database seed script for SimuVerse AI.

Populates roles, fictional demo accounts (Learner, Trainer, Admin), all 8 categories,
rubrics, scenario templates, the flagship 'The Midnight Security Alert' scenario,
featured scenarios across domains, and a sample completed simulation session.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

from app.agents.domain_catalog import CATEGORY_BLUEPRINTS
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
from app.evaluation.scoring import DEFAULT_WEIGHTS
from app.models.entities import (
    ApplicationSetting,
    EvaluationRubric,
    Scenario,
    ScenarioCharacter,
    ScenarioTemplate,
    SimulationCategory,
    SimulationSession,
    User,
    UserRole,
)
from app.services.auth_service import ensure_role
from app.services.simulation_service import (
    complete_simulation_session,
    process_simulation_turn,
    start_simulation_session,
)

CATEGORIES = [
    ("cybersecurity-incident-response", "Cybersecurity Incident Response", "Practice threat triage, evidence preservation, escalation, and containment on fictional simulated incidents.", "ShieldAlert", "Intermediate", "Simulated educational data only. Never executes attacks or connects to external systems.", 1),
    ("corporate-crisis-management", "Corporate Crisis Management", "Lead executive and cross-functional response during major service disruptions and stakeholder scrutiny.", "Building2", "Intermediate", "Fictional organization crisis drill for leadership training.", 2),
    ("customer-service-training", "Customer Service Training", "Navigate frustrated customers, warranty policies, empathy, and fair escalation paths.", "Headphones", "Beginner", "Educational customer interaction practice.", 3),
    ("software-engineering-simulation", "Software Engineering Simulation", "Stabilize failing production releases, weigh rollback vs. hotfix, and coordinate QA & DevOps.", "Code2", "Intermediate", "Simulated engineering incident scenario.", 4),
    ("interview-preparation", "Interview Preparation", "Practice adaptive technical system design and behavioral panel interviews with structured coaching.", "Briefcase", "Intermediate", "For learner development only — never used for automated employment decisions.", 5),
    ("emergency-preparedness", "Emergency Preparedness", "Rehearse tabletop escalation, accountability, and communications during fictional disruptions.", "AlertTriangle", "Beginner", "Educational tabletop exercise ONLY — not a substitute for official emergency instructions.", 6),
    ("business-decision-making", "Business Decision-Making", "Balance revenue headwinds, cloud costs, retention risk, and board expectations.", "TrendingUp", "Advanced", "Fictional business strategy exercise.", 7),
    ("custom-scenario", "Custom Scenario Generator", "Configure your own industry, difficulty, objectives, characters, and constraints with AI.", "Sparkles", "Intermediate", "User-configured scenarios are moderated and clearly labeled by generation mode.", 8),
]


def _ensure_user(db: Session, email: str, name: str, role_names: list[str], org: str, title: str, password: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        user = User(
            email=email,
            full_name=name,
            password_hash=hash_password(password),
            organization=org,
            job_title=title,
            is_active=True,
        )
        db.add(user)
        db.flush()
    existing_roles = {
        ur.role.name for ur in db.query(UserRole).filter(UserRole.user_id == user.id).all() if ur.role
    }
    for rn in role_names:
        if rn not in existing_roles:
            role = ensure_role(db, rn)
            db.add(UserRole(user_id=user.id, role_id=role.id))
    return user


def seed_database(db: Session) -> None:
    settings = get_settings()

    # 1. Roles
    ensure_role(db, "learner", "Participate in adaptive AI simulations and track progress")
    ensure_role(db, "trainer", "Configure rubrics, assign simulations, approve scenarios, view group analytics")
    ensure_role(db, "admin", "Manage users, roles, categories, system logs, moderation, and platform settings")

    # 2. Fictional Demo Accounts
    _ensure_user(db, settings.seed_admin_email, "Maya Patel", ["admin", "trainer", "learner"], "SimuVerse Enterprise", "Platform Administrator", settings.seed_default_password)
    trainer = _ensure_user(db, settings.seed_trainer_email, "Dr. Marcus Sterling", ["trainer", "learner"], "SimuVerse Academy", "Lead Simulation Designer", settings.seed_default_password)
    learner = _ensure_user(db, settings.seed_learner_email, "Jordan Rivera", ["learner"], "Northstar Logistics", "Security & Ops Specialist", settings.seed_default_password)

    # 3. Categories
    cat_map: dict[str, SimulationCategory] = {}
    for slug, name, desc, icon, diff, disclaimer, order in CATEGORIES:
        cat = db.query(SimulationCategory).filter(SimulationCategory.slug == slug).first()
        if cat is None:
            cat = SimulationCategory(
                slug=slug, name=name, description=desc, icon_name=icon,
                default_difficulty=diff, safety_disclaimer=disclaimer, is_active=True, sort_order=order,
            )
            db.add(cat)
            db.flush()
        cat_map[slug] = cat

    # 4. Default Rubric
    if db.query(EvaluationRubric).filter(EvaluationRubric.is_default.is_(True)).first() is None:
        db.add(
            EvaluationRubric(
                category_id=None,
                name="Enterprise Weighted Simulation Rubric",
                description="Default 5-dimension rubric totaling 100%.",
                criteria=[
                    {"key": "decision_making", "label": "Decision Making", "weight": 0.25},
                    {"key": "problem_solving", "label": "Problem Solving", "weight": 0.25},
                    {"key": "communication", "label": "Communication", "weight": 0.20},
                    {"key": "domain_knowledge", "label": "Domain Knowledge", "weight": 0.20},
                    {"key": "adaptability", "label": "Adaptability", "weight": 0.10},
                ],
                is_default=True,
                created_by=trainer.id,
            )
        )

    # 5. Platform Settings
    default_settings = [
        ("max_agent_retries", {"value": settings.max_agent_retries}, "Maximum critic-reviser retry loops per workflow", True),
        ("default_adaptive_difficulty", {"enabled": True, "min_observations": 2, "cooldown_turns": 2}, "Adaptive difficulty thresholds", True),
        ("content_moderation", {"enabled": True, "prompt_injection_guard": True}, "Safety & Responsible AI policies", False),
    ]
    for key, val, desc, pub in default_settings:
        if db.query(ApplicationSetting).filter(ApplicationSetting.key == key).first() is None:
            db.add(ApplicationSetting(key=key, value_json=val, description=desc, is_public=pub))

    # 6. Templates & Public Featured Scenarios
    midnight_scenario: Scenario | None = None
    for slug, bp in CATEGORY_BLUEPRINTS.items():
        cat = cat_map.get(slug)
        if cat is None:
            continue
        if db.query(ScenarioTemplate).filter(ScenarioTemplate.title == bp["default_title"]).first() is None:
            db.add(
                ScenarioTemplate(
                    category_id=cat.id,
                    title=bp["default_title"],
                    summary=bp["subtitle"],
                    industry=bp["industry"],
                    difficulty=cat.default_difficulty,
                    estimated_minutes=20,
                    max_turns=8,
                    learning_objectives=bp["objectives"],
                    default_characters=bp["characters"],
                    initial_environment=bp["environment"],
                    constraints="Fictional organization and simulated metrics only.",
                    is_featured=(slug == "cybersecurity-incident-response"),
                )
            )
        sc = db.query(Scenario).filter(Scenario.title == bp["default_title"], Scenario.is_public.is_(True)).first()
        if sc is None:
            sc = Scenario(
                category_id=cat.id,
                creator_id=trainer.id,
                title=bp["default_title"],
                subtitle=bp["subtitle"],
                description=bp["description"],
                industry=bp["industry"],
                difficulty=cat.default_difficulty,
                estimated_minutes=20,
                max_turns=8,
                learning_objectives=bp["objectives"],
                constraints="Fictional organization and simulated metrics only.",
                initial_environment=bp["environment"],
                success_conditions=[
                    "Prioritize evidence and verified facts before disruptive actions",
                    "Communicate clearly across technical and leadership stakeholders",
                    "Demonstrate at least 75% of scenario learning objectives",
                ],
                failure_conditions=[
                    "Ignore repeated escalation warnings",
                    "Cause critical drop in stability or stakeholder trust",
                ],
                branching_blueprint=[
                    {"branch_id": "resolved_exemplary", "label": "Exemplary Containment & Recovery", "trigger_condition": "Consistent evidence-backed decisions & timely escalation", "narrative_summary": "Risk contained cleanly with strong audit trail and stakeholder confidence.", "outcome_type": "exemplary"},
                    {"branch_id": "partial_containment", "label": "Partial Containment / Delayed Escalation", "trigger_condition": "Mixed prioritization or delayed stakeholder updates", "narrative_summary": "Impact mitigated, though avoidable delays leave improvement items.", "outcome_type": "partial"},
                    {"branch_id": "escalating_disruption", "label": "Escalating Compromise & Service Disruption", "trigger_condition": "Risky shortcuts or neglected evidence preservation", "narrative_summary": "Compounding risk disrupts operations until recovery actions occur.", "outcome_type": "escalated"},
                ],
                evaluation_criteria=dict(DEFAULT_WEIGHTS),
                generation_mode="demo",
                approval_status="approved",
                is_public=True,
                is_featured=(slug in {"cybersecurity-incident-response", "software-engineering-simulation", "corporate-crisis-management"}),
                version=1,
                validation_summary={"is_valid": True, "checks_passed": ["content_safety", "objectives_defined", "branching_completeness", "character_diversity"]},
                safety_disclaimer=cat.safety_disclaimer,
            )
            db.add(sc)
            db.flush()
            for ch in bp["characters"]:
                db.add(ScenarioCharacter(scenario_id=sc.id, **ch))
        if slug == "cybersecurity-incident-response":
            midnight_scenario = sc

    db.commit()

    # 7. Seed one completed flagship run for learner dashboard richness (idempotent)
    if midnight_scenario and db.query(SimulationSession).filter(SimulationSession.user_id == learner.id).count() == 0:
        session = start_simulation_session(db, user=learner, scenario_id=midnight_scenario.id)
        turns = [
            ("alex_morgan", "Alex, please preserve all SIEM and authentication logs for Emma's account and verify the suspicious login IP range and invoice email headers before any reset."),
            ("priya_sharma", "Priya, revoke Emma's active sessions and rotate her MFA credentials carefully without disrupting nightly order processing jobs."),
            ("daniel_lee", "Daniel, I am escalating Alert SEC-4092 with our documented timeline so leadership gets factual updates, and I'm checking in with Emma to reassure her."),
        ]
        for target, action in turns:
            process_simulation_turn(db, session=session, user=learner, raw_action_text=action, target_character_key=target)
        complete_simulation_session(db, session=session, user=learner)


if __name__ == "__main__":
    init_db()
    session = SessionLocal()
    try:
        seed_database(session)
        print("SimuVerse AI database seeded successfully.")
    finally:
        session.close()
