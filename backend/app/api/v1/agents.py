"""Agent pipeline status, run history, and read-only tool call endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AgentRun, Incident, ToolCall
from app.schemas import AgentRunOut, ToolCallOut

router = APIRouter(prefix="/agents", tags=["agents"])

CANONICAL_AGENTS = [
    {"order": 1, "name": "signal_observer", "label": "Signal Observer", "role": "Normalize signal, source, timestamp & component"},
    {"order": 2, "name": "incident_detector", "label": "Incident Detector", "role": "Classify genuine vs false positive, severity & domain"},
    {"order": 3, "name": "hypothesis_generator", "label": "Hypothesis Generator", "role": "Generate competing causes with support/refute criteria"},
    {"order": 4, "name": "evidence_investigator", "label": "Evidence Investigator", "role": "Read-only evidence retrieval with hash & trust level"},
    {"order": 5, "name": "timeline_reconstructor", "label": "Timeline Reconstructor", "role": "Chronological event ordering & earliest abnormality"},
    {"order": 6, "name": "dependency_analyst", "label": "Dependency Analyst", "role": "NetworkX upstream & downstream propagation analysis"},
    {"order": 7, "name": "root_cause_intelligence", "label": "Root Cause Intelligence", "role": "Causal chain, rejected hypotheses, gaps & confidence score"},
    {"order": 8, "name": "evidence_validator", "label": "Evidence Validator", "role": "Audit evidence IDs, contradictions & retry/inconclusive routing"},
    {"order": 9, "name": "remediation_advisor", "label": "Remediation Advisor", "role": "Advisory action, risk, validation & rollback (no execution)"},
    {"order": 10, "name": "approval_package_generator", "label": "Approval Package Generator", "role": "Compile JSON, Markdown & PDF review package"},
]


@router.get("/status")
def get_agents_status(
    incident_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    target_incident = None
    if incident_id:
        target_incident = db.query(Incident).filter(Incident.id == incident_id).first()
    else:
        target_incident = db.query(Incident).order_by(Incident.updated_at.desc()).first()

    runs: list[AgentRun] = []
    if target_incident:
        runs = (
            db.query(AgentRun)
            .filter(AgentRun.incident_id == target_incident.id)
            .order_by(AgentRun.agent_order.asc(), AgentRun.attempt.desc())
            .all()
        )

    latest_by_agent: dict[str, AgentRun] = {}
    attempts_by_agent: dict[str, int] = {}
    for run in runs:
        attempts_by_agent[run.agent_name] = max(attempts_by_agent.get(run.agent_name, 0), run.attempt)
        if run.agent_name not in latest_by_agent:
            latest_by_agent[run.agent_name] = run

    stages = []
    for spec in CANONICAL_AGENTS:
        run = latest_by_agent.get(spec["name"])
        stages.append(
            {
                "order": spec["order"],
                "agent_name": spec["name"],
                "label": spec["label"],
                "role": spec["role"],
                "status": run.status if run else "IDLE",
                "attempt": attempts_by_agent.get(spec["name"], 0),
                "duration_ms": run.duration_ms if run else 0,
                "output_summary": run.output_summary if run else "",
                "started_at": run.started_at.isoformat() if run and run.started_at else None,
                "completed_at": run.completed_at.isoformat() if run and run.completed_at else None,
            }
        )

    return {
        "incident_id": target_incident.id if target_incident else None,
        "incident_status": target_incident.status if target_incident else "IDLE",
        "execution_permitted": False,
        "stages": stages,
    }


@router.get("/runs", response_model=list[AgentRunOut])
def list_agent_runs(
    incident_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(AgentRun)
    if incident_id:
        q = q.filter(AgentRun.incident_id == incident_id)
    return q.order_by(AgentRun.started_at.desc()).limit(limit).all()


@router.get("/tools", response_model=list[ToolCallOut])
def list_tool_calls(
    incident_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(ToolCall)
    if incident_id:
        q = q.filter(ToolCall.incident_id == incident_id)
    return q.order_by(ToolCall.created_at.desc()).limit(limit).all()
