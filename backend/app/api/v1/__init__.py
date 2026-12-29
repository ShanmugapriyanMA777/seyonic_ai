"""v1 API router aggregation."""

from fastapi import APIRouter
from app.api.v1 import agents, approvals, audit, auth, incidents, scenarios, signals, stats, system

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(system.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(signals.router)
api_v1_router.include_router(incidents.router)
api_v1_router.include_router(approvals.router)
api_v1_router.include_router(agents.router)
api_v1_router.include_router(stats.router)
api_v1_router.include_router(audit.router)
api_v1_router.include_router(scenarios.router)
