"""Aggregated /api/v1 router."""

from fastapi import APIRouter

from app.api.v1 import admin, agents, analytics, auth, evaluations, scenarios, simulations, trainer

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router)
api_v1_router.include_router(scenarios.router)
api_v1_router.include_router(simulations.router)
api_v1_router.include_router(evaluations.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(agents.router)
api_v1_router.include_router(trainer.router)
api_v1_router.include_router(admin.router)
