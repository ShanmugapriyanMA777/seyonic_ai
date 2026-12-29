"""Synthetic scenario registry and end-to-end scenario runner endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth import get_optional_user
from app.database import get_db
from app.models import Incident, Scenario, User
from app.schemas import ScenarioOut, SignalCreate
from app.api.v1.signals import ingest_signal_record
from app.security.prompt_injection import inspect_untrusted_text
from app.security.redactor import redact_text
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioOut])
def list_scenarios(db: Session = Depends(get_db)):
    return (
        db.query(Scenario)
        .order_by(Scenario.is_primary_demo.desc(), Scenario.name.asc())
        .all()
    )


@router.post("/{scenario_id}/run")
def run_scenario(
    scenario_id: str,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    scenario = (
        db.query(Scenario)
        .filter((Scenario.id == scenario_id) | (Scenario.slug == scenario_id))
        .first()
    )
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found.",
        )

    actor = current_user.username if current_user else "scenario_runner"
    actor_role = current_user.role if current_user else "analyst"

    sig_spec = scenario.signal_payload
    clean_title = inspect_untrusted_text(redact_text(sig_spec.get("title", scenario.name)))["sanitized_text"]
    clean_desc = inspect_untrusted_text(redact_text(sig_spec.get("summary", scenario.description)))["sanitized_text"]
    incident = Incident(
        title=clean_title,
        description=clean_desc,
        severity=sig_spec.get("severity_hint", scenario.severity_hint),
        status="OPEN",
        failure_domain="UNKNOWN",
        component=sig_spec.get("component", "unknown-component"),
        environment="synthetic-demo",
        scenario_id=scenario.id,
        is_synthetic=True,
        execution_permitted=False,
    )
    db.add(incident)
    db.flush()

    signal_create = SignalCreate(
        source=sig_spec.get("source", "synthetic_monitor"),
        component=sig_spec.get("component", "unknown-component"),
        signal_type=sig_spec.get("signal_type", "pipeline_alert"),
        severity_hint=sig_spec.get("severity_hint", scenario.severity_hint),
        summary=sig_spec.get("summary", scenario.description),
        raw_payload=sig_spec.get("raw_payload", {}),
        environment="synthetic-demo",
        is_synthetic=True,
        scenario_id=scenario.id,
        auto_create_incident=False,
    )
    ingest_signal_record(db, signal_create, incident=incident, actor=actor, actor_role=actor_role)

    record_audit_event(
        db,
        incident_id=incident.id,
        actor=actor,
        actor_role=actor_role,
        action="SCENARIO_LAUNCHED",
        resource_type="scenario",
        resource_id=scenario.id,
        details={"slug": scenario.slug, "is_synthetic": True},
    )
    db.commit()

    from app.services.investigation_service import run_incident_investigation

    result = run_incident_investigation(db, incident.id, actor=actor, actor_role=actor_role)
    return result
