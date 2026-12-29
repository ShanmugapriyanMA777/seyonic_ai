"""Dashboard statistics and chart aggregation endpoint."""

from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AgentRun, ApprovalPackage, Diagnosis, Incident

router = APIRouter(tags=["stats"])


@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    incidents = db.query(Incident).order_by(Incident.created_at.desc()).all()
    packages = db.query(ApprovalPackage).all()
    diagnoses = db.query(Diagnosis).all()
    runs = db.query(AgentRun).all()

    status_counts = Counter(i.status for i in incidents)
    severity_counts = Counter(i.severity for i in incidents)
    domain_counts = Counter(i.failure_domain for i in incidents)
    package_counts = Counter(p.status for p in packages)

    investigated_count = sum(
        1
        for i in incidents
        if i.status
        in {
            "PENDING_HUMAN_APPROVAL",
            "APPROVED",
            "REJECTED",
            "MORE_EVIDENCE_REQUIRED",
            "INCONCLUSIVE",
            "FALSE_POSITIVE",
        }
    )
    active_count = sum(1 for i in incidents if i.status in {"OPEN", "INVESTIGATING"})
    pending_approval_count = package_counts.get("PENDING_HUMAN_APPROVAL", 0)
    false_positive_count = status_counts.get("FALSE_POSITIVE", 0)
    inconclusive_count = status_counts.get("INCONCLUSIVE", 0)

    avg_confidence = 0.0
    if diagnoses:
        avg_confidence = round(sum(d.confidence_score for d in diagnoses) / len(diagnoses), 3)

    return {
        "summary": {
            "total_incidents": len(incidents),
            "investigated_count": investigated_count,
            "active_count": active_count,
            "pending_approval_count": pending_approval_count,
            "false_positive_count": false_positive_count,
            "inconclusive_count": inconclusive_count,
            "approved_count": package_counts.get("APPROVED", 0),
            "rejected_count": package_counts.get("REJECTED", 0),
            "avg_confidence": avg_confidence,
            "total_agent_runs": len(runs),
            "execution_permitted": False,
        },
        "charts": {
            "by_severity": [{"name": k, "value": v} for k, v in severity_counts.items()],
            "by_status": [{"name": k, "value": v} for k, v in status_counts.items()],
            "by_domain": [{"name": k, "value": v} for k, v in domain_counts.items()],
            "confidence_series": [
                {
                    "incident_id": i.id,
                    "title": i.title[:28],
                    "confidence": round((i.confidence_score or 0.0) * 100, 1),
                    "status": i.status,
                }
                for i in incidents[:10]
            ],
        },
    }
