"""Signal intake endpoint with mandatory secret redaction and injection inspection."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.auth import get_optional_user
from app.database import get_db
from app.models import Incident, Signal, User
from app.schemas import SignalCreate, SignalOut
from app.security.prompt_injection import inspect_untrusted_text
from app.security.redactor import redact_data, redact_text
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/signals", tags=["signals"])


def ingest_signal_record(
    db: Session,
    payload: SignalCreate,
    *,
    incident: Incident | None = None,
    actor: str = "system",
    actor_role: str = "system",
) -> tuple[Signal, Incident | None]:
    masked_summary = redact_text(payload.summary)
    masked_raw = redact_data(payload.raw_payload)
    inj_summary = inspect_untrusted_text(masked_summary)
    inj_raw = inspect_untrusted_text(str(masked_raw))
    injection_detected = bool(inj_summary["injection_detected"] or inj_raw["injection_detected"])

    target_incident = incident
    if target_incident is None and payload.auto_create_incident:
        target_incident = Incident(
            title=f"{payload.component}: {inj_summary['sanitized_text'][:110]}",
            description=inj_summary["sanitized_text"],
            severity=payload.severity_hint.upper() if payload.severity_hint else "MEDIUM",
            status="OPEN",
            failure_domain="UNKNOWN",
            component=payload.component,
            environment=payload.environment,
            scenario_id=payload.scenario_id,
            is_synthetic=payload.is_synthetic,
            execution_permitted=False,
        )
        db.add(target_incident)
        db.flush()

    sig_time = payload.signal_time or datetime.now(timezone.utc)
    signal = Signal(
        incident_id=target_incident.id if target_incident else None,
        source=payload.source,
        signal_time=sig_time,
        component=payload.component,
        signal_type=payload.signal_type,
        severity_hint=payload.severity_hint.upper() if payload.severity_hint else "MEDIUM",
        summary=inj_summary["sanitized_text"],
        raw_payload=masked_raw,
        normalized_payload={
            "source": payload.source,
            "component": payload.component,
            "signal_type": payload.signal_type,
            "signal_time": sig_time.isoformat(),
            "severity_hint": payload.severity_hint.upper() if payload.severity_hint else "MEDIUM",
            "environment": payload.environment,
            "injection_flags": list(set(inj_summary["flags"] + inj_raw["flags"])),
        },
        is_synthetic=payload.is_synthetic,
        injection_detected=injection_detected,
    )
    db.add(signal)
    db.flush()

    record_audit_event(
        db,
        incident_id=target_incident.id if target_incident else None,
        actor=actor,
        actor_role=actor_role,
        action="SIGNAL_INGESTED",
        resource_type="signal",
        resource_id=signal.id,
        status="FLAGGED_INJECTION" if injection_detected else "OK",
        details={
            "source": signal.source,
            "component": signal.component,
            "is_synthetic": signal.is_synthetic,
            "injection_detected": injection_detected,
        },
    )
    return signal, target_incident


@router.post("", response_model=SignalOut, status_code=status.HTTP_201_CREATED)
def create_signal(
    payload: SignalCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    actor = current_user.username if current_user else "intake_api"
    actor_role = current_user.role if current_user else "intake"
    signal, target_incident = ingest_signal_record(
        db,
        payload,
        actor=actor,
        actor_role=actor_role,
    )
    db.commit()
    db.refresh(signal)

    if payload.auto_investigate and target_incident is not None:
        from app.services.investigation_service import run_incident_investigation

        run_incident_investigation(db, target_incident.id, actor=actor, actor_role=actor_role)
        db.refresh(signal)

    return SignalOut.model_validate(signal)
