"""Audit search, incident audit trail, and JSON/CSV export endpoints."""

import json
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AuditLog
from app.schemas import AuditLogOut
from app.services.audit_service import export_audit_csv

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditLogOut])
def search_audit_logs(
    q: str | None = Query(default=None),
    action: str | None = Query(default=None),
    actor: str | None = Query(default=None),
    status: str | None = Query(default=None),
    incident_id: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if incident_id:
        query = query.filter(AuditLog.incident_id == incident_id)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    if actor:
        query = query.filter(AuditLog.actor.ilike(f"%{actor}%"))
    if status:
        query = query.filter(AuditLog.status == status)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                AuditLog.action.ilike(pattern),
                AuditLog.actor.ilike(pattern),
                AuditLog.resource_type.ilike(pattern),
                AuditLog.resource_id.ilike(pattern),
                AuditLog.incident_id.ilike(pattern),
            )
        )
    return query.order_by(AuditLog.created_at.desc()).limit(limit).all()


# NOTE: /export MUST be declared before /{incident_id} so 'export' is not parsed as incident_id.
@router.get("/export")
def export_audit_logs(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    incident_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if incident_id:
        query = query.filter(AuditLog.incident_id == incident_id)
    logs = query.order_by(AuditLog.created_at.desc()).all()

    if format == "csv":
        csv_body = export_audit_csv(logs)
        return Response(
            content=csv_body,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="seyonic-audit-logs.csv"'},
        )

    payload = [AuditLogOut.model_validate(row).model_dump(mode="json") for row in logs]
    return Response(
        content=json.dumps({"count": len(payload), "execution_permitted": False, "logs": payload}, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="seyonic-audit-logs.json"'},
    )


@router.get("/{incident_id}", response_model=list[AuditLogOut])
def get_incident_audit(incident_id: str, db: Session = Depends(get_db)):
    return (
        db.query(AuditLog)
        .filter(AuditLog.incident_id == incident_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
