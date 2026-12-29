"""Health and sanitized Settings status endpoints (never exposing secrets)."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db

router = APIRouter(tags=["system"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    db_error = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:  # pragma: no cover
        db_error = str(exc)

    settings = get_settings()
    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.app_name,
        "environment": settings.app_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": {
            "connected": db_ok,
            "backend": settings.database_backend_label,
            "error": db_error,
        },
        "safety_invariants": {
            "execution_permitted": False,
            "read_only_investigation_only": True,
            "synthetic_demo_mode": settings.synthetic_demo_mode,
        },
    }


@router.get("/settings/status")
def settings_status(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # pragma: no cover
        db_ok = False

    return {
        "model": {
            "mode": settings.model_mode,
            "deterministic_demo_ready": True,
            "external_llm_configured": bool(settings.openai_api_key or settings.gemini_api_key),
            "provider_status": "DETERMINISTIC_LOCAL_ENGINE"
            if settings.model_mode == "deterministic" or not (settings.openai_api_key or settings.gemini_api_key)
            else "EXTERNAL_LLM_OPTIONAL_ENRICHMENT",
        },
        "database": {
            "connected": db_ok,
            "backend": settings.database_backend_label,
            "alembic_managed": True,
        },
        "connectors": [
            {
                "name": "Telemetry & Log Store",
                "mode": "SIMULATED_READ_ONLY" if settings.synthetic_demo_mode else "READ_ONLY",
                "status": "ACTIVE_SYNTHETIC" if settings.synthetic_demo_mode else "ACTIVE",
                "write_capable": False,
            },
            {
                "name": "Schema & Lineage Registry",
                "mode": "SIMULATED_READ_ONLY",
                "status": "ACTIVE_SYNTHETIC",
                "write_capable": False,
            },
            {
                "name": "Git Diff Inspector",
                "mode": "SIMULATED_READ_ONLY",
                "status": "ACTIVE_SYNTHETIC",
                "write_capable": False,
            },
            {
                "name": "Prometheus / OTel / OpenSearch / pgvector",
                "mode": "DEFERRED_POST_DEMO",
                "status": "NOT_ENABLED",
                "write_capable": False,
            },
            {
                "name": "Remediation Executor",
                "mode": "PERMANENTLY_DISABLED",
                "status": "PROHIBITED_BY_POLICY",
                "write_capable": False,
            },
        ],
        "confidence_weights": {
            "evidence_coverage": settings.confidence_weight_coverage,
            "source_diversity": settings.confidence_weight_diversity,
            "timeline_consistency": settings.confidence_weight_timeline,
            "completeness": settings.confidence_weight_completeness,
            "contradiction_penalty": settings.confidence_contradiction_penalty,
            "threshold": settings.confidence_threshold,
        },
        "safety": {
            "execution_permitted": False,
            "approval_disclaimer": settings.approval_disclaimer,
            "secret_redaction": "ACTIVE",
            "prompt_injection_guard": "ACTIVE",
        },
    }
