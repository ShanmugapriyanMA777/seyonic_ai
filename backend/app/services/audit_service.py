"""Tamper-evident, secret-redacted audit logging and export service."""

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session
from app.models import AuditLog
from app.security.redactor import redact_data


def compute_event_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    *,
    actor: str,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str,
    status: str = "OK",
    incident_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    masked_details = redact_data(details or {})
    created_at = datetime.now(timezone.utc)
    event_hash = compute_event_hash(
        {
            "incident_id": incident_id,
            "actor": actor,
            "actor_role": actor_role,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "status": status,
            "details": masked_details,
            "created_at": created_at.isoformat(),
        }
    )
    entry = AuditLog(
        incident_id=incident_id,
        actor=actor,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        status=status,
        details=masked_details,
        event_hash=event_hash,
        created_at=created_at,
    )
    db.add(entry)
    db.flush()
    return entry


def export_audit_csv(logs: list[AuditLog]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "created_at",
            "incident_id",
            "actor",
            "actor_role",
            "action",
            "resource_type",
            "resource_id",
            "status",
            "event_hash",
            "details",
        ]
    )
    for row in logs:
        writer.writerow(
            [
                row.id,
                row.created_at.isoformat() if row.created_at else "",
                row.incident_id or "",
                row.actor,
                row.actor_role,
                row.action,
                row.resource_type,
                row.resource_id,
                row.status,
                row.event_hash,
                json.dumps(redact_data(row.details), sort_keys=True),
            ]
        )
    return output.getvalue()
