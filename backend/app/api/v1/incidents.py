"""Incident lifecycle, investigation trigger, and artifact retrieval endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.auth import get_optional_user
from app.database import get_db
from app.models import (
    ApprovalDecision,
    ApprovalPackage,
    DependencyEdge,
    Diagnosis,
    Evidence,
    Hypothesis,
    Incident,
    Recommendation,
    Signal,
    TimelineEvent,
    User,
)
from app.schemas import (
    ApprovalDecisionOut,
    ApprovalPackageOut,
    DependencyEdgeOut,
    DiagnosisOut,
    EvidenceOut,
    HypothesisOut,
    IncidentCreate,
    IncidentOut,
    RecommendationOut,
    SignalCreate,
    TimelineEventOut,
)
from app.security.prompt_injection import inspect_untrusted_text
from app.security.redactor import redact_data, redact_text
from app.services.audit_service import record_audit_event
from app.api.v1.signals import ingest_signal_record

router = APIRouter(prefix="/incidents", tags=["incidents"])


def _get_incident_or_404(db: Session, incident_id: str) -> Incident:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident '{incident_id}' not found.")
    return incident


@router.post("", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    actor = current_user.username if current_user else "intake_api"
    actor_role = current_user.role if current_user else "intake"

    incident = Incident(
        title=inspect_untrusted_text(redact_text(payload.title))["sanitized_text"],
        description=inspect_untrusted_text(redact_text(payload.description))["sanitized_text"],
        severity=payload.severity.upper(),
        status="OPEN",
        failure_domain=payload.failure_domain,
        component=payload.component,
        environment=payload.environment,
        scenario_id=payload.scenario_id,
        is_synthetic=payload.is_synthetic,
        execution_permitted=False,
    )
    db.add(incident)
    db.flush()

    sig_payload = payload.signal or SignalCreate(
        source="manual_intake",
        signal_time=datetime.now(timezone.utc),
        component=payload.component,
        signal_type="incident_intake",
        severity_hint=payload.severity.upper(),
        summary=payload.description or payload.title,
        raw_payload=redact_data(payload.telemetry_override or {"title": payload.title}),
        environment=payload.environment,
        is_synthetic=payload.is_synthetic,
        scenario_id=payload.scenario_id,
        auto_create_incident=False,
    )
    ingest_signal_record(db, sig_payload, incident=incident, actor=actor, actor_role=actor_role)

    record_audit_event(
        db,
        incident_id=incident.id,
        actor=actor,
        actor_role=actor_role,
        action="INCIDENT_CREATED",
        resource_type="incident",
        resource_id=incident.id,
        details={"severity": incident.severity, "component": incident.component},
    )
    db.commit()
    db.refresh(incident)

    if payload.auto_investigate:
        from app.services.investigation_service import run_incident_investigation

        run_incident_investigation(
            db,
            incident.id,
            actor=actor,
            actor_role=actor_role,
            telemetry_override=payload.telemetry_override,
        )
        db.refresh(incident)

    return IncidentOut.model_validate(incident)


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(Incident)
    if status_filter:
        q = q.filter(Incident.status == status_filter)
    if severity:
        q = q.filter(Incident.severity == severity.upper())
    return q.order_by(Incident.created_at.desc()).limit(limit).all()


@router.get("/{incident_id}")
def get_incident_detail(incident_id: str, db: Session = Depends(get_db)):
    incident = _get_incident_or_404(db, incident_id)
    signals = db.query(Signal).filter(Signal.incident_id == incident_id).all()
    diagnosis = db.query(Diagnosis).filter(Diagnosis.incident_id == incident_id).first()
    package = db.query(ApprovalPackage).filter(ApprovalPackage.incident_id == incident_id).first()
    return {
        "incident": IncidentOut.model_validate(incident),
        "signal_count": len(signals),
        "signals": [
            {
                "id": s.id,
                "source": s.source,
                "signal_time": s.signal_time.isoformat(),
                "component": s.component,
                "signal_type": s.signal_type,
                "severity_hint": s.severity_hint,
                "summary": s.summary,
                "injection_detected": s.injection_detected,
                "is_synthetic": s.is_synthetic,
            }
            for s in signals
        ],
        "diagnosis": DiagnosisOut.model_validate(diagnosis) if diagnosis else None,
        "approval_package_status": package.status if package else None,
        "execution_permitted": False,
    }


@router.post("/{incident_id}/investigate")
def trigger_investigation(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    _get_incident_or_404(db, incident_id)
    actor = current_user.username if current_user else "investigator_api"
    actor_role = current_user.role if current_user else "analyst"

    from app.services.investigation_service import run_incident_investigation

    result = run_incident_investigation(db, incident_id, actor=actor, actor_role=actor_role)
    return result


@router.get("/{incident_id}/evidence", response_model=list[EvidenceOut])
def get_incident_evidence(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    return (
        db.query(Evidence)
        .filter(Evidence.incident_id == incident_id)
        .order_by(Evidence.event_time.asc())
        .all()
    )


@router.get("/{incident_id}/timeline", response_model=list[TimelineEventOut])
def get_incident_timeline(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    return (
        db.query(TimelineEvent)
        .filter(TimelineEvent.incident_id == incident_id)
        .order_by(TimelineEvent.sequence_order.asc(), TimelineEvent.event_time.asc())
        .all()
    )


@router.get("/{incident_id}/dependencies", response_model=list[DependencyEdgeOut])
def get_incident_dependencies(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    return db.query(DependencyEdge).filter(DependencyEdge.incident_id == incident_id).all()


@router.get("/{incident_id}/hypotheses", response_model=list[HypothesisOut])
def get_incident_hypotheses(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    return (
        db.query(Hypothesis)
        .filter(Hypothesis.incident_id == incident_id)
        .order_by(Hypothesis.score.desc())
        .all()
    )


@router.get("/{incident_id}/diagnosis", response_model=DiagnosisOut | None)
def get_incident_diagnosis(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    diagnosis = db.query(Diagnosis).filter(Diagnosis.incident_id == incident_id).first()
    if not diagnosis:
        return None
    return DiagnosisOut.model_validate(diagnosis)


@router.get("/{incident_id}/recommendations", response_model=list[RecommendationOut])
def get_incident_recommendations(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    return db.query(Recommendation).filter(Recommendation.incident_id == incident_id).all()


@router.get("/{incident_id}/approval-package", response_model=ApprovalPackageOut | None)
def get_incident_approval_package(incident_id: str, db: Session = Depends(get_db)):
    _get_incident_or_404(db, incident_id)
    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.incident_id == incident_id).first()
    if not pkg:
        return None
    decisions = (
        db.query(ApprovalDecision)
        .filter(ApprovalDecision.approval_package_id == pkg.id)
        .order_by(ApprovalDecision.created_at.desc())
        .all()
    )
    out = ApprovalPackageOut.model_validate(pkg)
    out.decisions = [ApprovalDecisionOut.model_validate(d) for d in decisions]
    return out


@router.get("/{incident_id}/approval-package/export")
def export_incident_approval_package(
    incident_id: str,
    format: str = Query(default="json", pattern="^(json|markdown|md|pdf)$"),
    db: Session = Depends(get_db),
):
    _get_incident_or_404(db, incident_id)
    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.incident_id == incident_id).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No approval package generated yet.")
    from app.api.v1.approvals import export_approval_package

    return export_approval_package(package_id=pkg.id, format=format, db=db)
