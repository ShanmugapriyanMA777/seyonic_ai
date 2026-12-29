"""Human approval package queue, reviewer decision recording, and JSON/Markdown/PDF exports."""

import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.auth import require_reviewer
from app.database import get_db
from app.models import ApprovalDecision, ApprovalPackage, Incident, User
from app.schemas import ApprovalDecisionOut, ApprovalDecisionRequest, ApprovalPackageOut
from app.security.redactor import redact_text
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/approval-packages", tags=["approvals"])


def _serialize_package(db: Session, pkg: ApprovalPackage) -> ApprovalPackageOut:
    decisions = (
        db.query(ApprovalDecision)
        .filter(ApprovalDecision.approval_package_id == pkg.id)
        .order_by(ApprovalDecision.created_at.desc())
        .all()
    )
    out = ApprovalPackageOut.model_validate(pkg)
    out.decisions = [ApprovalDecisionOut.model_validate(d) for d in decisions]
    return out


@router.get("", response_model=list[ApprovalPackageOut])
def list_approval_packages(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(ApprovalPackage)
    if status_filter:
        q = q.filter(ApprovalPackage.status == status_filter)
    packages = q.order_by(ApprovalPackage.created_at.desc()).all()
    return [_serialize_package(db, pkg) for pkg in packages]


@router.get("/{package_id}", response_model=ApprovalPackageOut)
def get_approval_package(package_id: str, db: Session = Depends(get_db)):
    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval package not found.")
    return _serialize_package(db, pkg)


@router.post("/{package_id}/decision", response_model=ApprovalPackageOut)
def submit_approval_decision(
    package_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_reviewer),
):
    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval package not found.")

    incident = db.query(Incident).filter(Incident.id == pkg.incident_id).first()
    masked_comment = redact_text(payload.comment)

    decision_row = ApprovalDecision(
        approval_package_id=pkg.id,
        incident_id=pkg.incident_id,
        decision=payload.decision,
        reviewer_id=reviewer.id,
        reviewer_username=reviewer.username,
        reviewer_role=reviewer.role,
        comment=masked_comment,
        execution_permitted=False,
    )
    db.add(decision_row)

    pkg.status = payload.decision
    pkg.execution_permitted = False
    if incident:
        incident.status = payload.decision
        incident.execution_permitted = False

    record_audit_event(
        db,
        incident_id=pkg.incident_id,
        actor=reviewer.username,
        actor_role=reviewer.role,
        action=f"APPROVAL_DECISION_{payload.decision}",
        resource_type="approval_package",
        resource_id=pkg.id,
        status="OK",
        details={
            "decision": payload.decision,
            "comment": masked_comment,
            "execution_permitted": False,
            "note": "Engineering decision recorded only. No remediation execution path exists.",
        },
    )
    db.commit()
    db.refresh(pkg)
    return _serialize_package(db, pkg)


@router.get("/{package_id}/export")
def export_approval_package(
    package_id: str,
    format: str = Query(default="json", pattern="^(json|markdown|md|pdf)$"),
    db: Session = Depends(get_db),
):
    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval package not found.")

    from app.services.exporter import render_package_pdf

    if format in ("markdown", "md"):
        return Response(
            content=pkg.package_markdown,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{pkg.id}.md"'},
        )
    if format == "pdf":
        pdf_bytes = render_package_pdf(pkg)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{pkg.id}.pdf"'},
        )
    return Response(
        content=json.dumps(pkg.package_json, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{pkg.id}.json"'},
    )
