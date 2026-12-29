"""FastAPI application entrypoint for Seyonic AI."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import api_v1_router
from app.auth import seed_default_users
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.services.scenario_service import seed_scenarios


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_default_users(db)
        seed_scenarios(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Seyonic AI — Autonomous Incident Intelligence & Remediation Advisory System",
        version="0.1.0",
        description=(
            "From Signal to Root Cause. From Diagnosis to Approved Action. "
            "Investigate and recommend only; execution_permitted is permanently false."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_v1_router)

    @app.get("/")
    def root():
        return {
            "service": settings.app_name,
            "tagline": "From Signal to Root Cause. From Diagnosis to Approved Action.",
            "api_prefix": "/api/v1",
            "execution_permitted": False,
        }

    return app


app = create_app()
