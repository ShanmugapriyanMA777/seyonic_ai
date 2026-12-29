"""Orchestrates the 10-agent LangGraph investigation and persists results across all database tables."""

from datetime import datetime, timezone
from typing import Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.agents.graph import build_investigation_graph
from app.models import (
    AgentRun,
    ApprovalPackage,
    DependencyEdge,
    Diagnosis,
    Evidence,
    Hypothesis,
    Incident,
    Recommendation,
    Scenario,
    Signal,
    TimelineEvent,
    ToolCall,
)
from app.security.redactor import redact_data, redact_text
from app.services.audit_service import record_audit_event


def _parse_dt(val: str | None) -> datetime:
    if not val:
        return datetime.now(timezone.utc)
    cleaned = str(val).strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def run_incident_investigation(
    db: Session,
    incident_id: str,
    *,
    actor: str = "system",
    actor_role: str = "system",
    telemetry_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident '{incident_id}' not found.")

    signal = (
        db.query(Signal)
        .filter(Signal.incident_id == incident_id)
        .order_by(Signal.created_at.asc())
        .first()
    )
    if not signal:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incident has no signal to investigate.")

    telemetry_bundle: dict[str, Any] = telemetry_override or {}
    if not telemetry_bundle and incident.scenario_id:
        scenario = db.query(Scenario).filter(Scenario.id == incident.scenario_id).first()
        if scenario:
            telemetry_bundle = dict(scenario.telemetry_bundle)
    if not telemetry_bundle and isinstance(signal.raw_payload, dict) and "telemetry_bundle" in signal.raw_payload:
        telemetry_bundle = dict(signal.raw_payload["telemetry_bundle"])

    incident.status = "INVESTIGATING"
    incident.execution_permitted = False
    db.flush()

    # Clear prior investigation outputs if re-running on same incident
    for model_cls in (
        Evidence,
        Hypothesis,
        TimelineEvent,
        DependencyEdge,
        Diagnosis,
        Recommendation,
        ApprovalPackage,
        AgentRun,
        ToolCall,
    ):
        db.query(model_cls).filter(model_cls.incident_id == incident_id).delete()
    db.flush()

    initial_state = {
        "incident_id": incident.id,
        "scenario_id": incident.scenario_id,
        "actor": actor,
        "actor_role": actor_role,
        "is_synthetic": incident.is_synthetic,
        "execution_permitted": False,
        "raw_signal": {
            "source": signal.source,
            "signal_time": signal.signal_time.isoformat(),
            "component": signal.component,
            "signal_type": signal.signal_type,
            "severity_hint": signal.severity_hint,
            "summary": signal.summary,
            "raw_payload": signal.raw_payload,
            "is_synthetic": signal.is_synthetic,
            "injection_detected": signal.injection_detected,
            "injection_flags": signal.normalized_payload.get("injection_flags", [])
            if isinstance(signal.normalized_payload, dict)
            else [],
        },
        "telemetry_bundle": telemetry_bundle,
        "investigation_pass": 0,
        "evidence_items": [],
        "agent_runs": [],
        "tool_calls": [],
        "audit_events": [],
    }

    graph = build_investigation_graph()
    final_state = graph.invoke(initial_state)

    # Persist Agent Runs & Tool Calls
    now = datetime.now(timezone.utc)
    for run in final_state.get("agent_runs", []):
        db.add(
            AgentRun(
                incident_id=incident.id,
                agent_name=run["agent_name"],
                agent_order=run["agent_order"],
                attempt=run.get("attempt", 1),
                status=run.get("status", "COMPLETED"),
                started_at=now,
                completed_at=now,
                duration_ms=run.get("duration_ms", 1),
                input_summary=redact_text(run.get("input_summary", "")),
                output_summary=redact_text(run.get("output_summary", "")),
            )
        )

    for tc in final_state.get("tool_calls", []):
        db.add(
            ToolCall(
                incident_id=incident.id,
                agent_name=tc["agent_name"],
                tool_name=tc["tool_name"],
                access_mode="READ_ONLY",
                status=tc.get("status", "SUCCESS"),
                query_params=redact_data(tc.get("query_params", {})),
                result_summary=redact_text(tc.get("result_summary", "")),
                duration_ms=tc.get("duration_ms", 1),
            )
        )

    if final_state.get("is_false_positive"):
        incident.status = "FALSE_POSITIVE"
        incident.failure_domain = final_state.get("failure_domain", "BENIGN_NOISE")
        incident.severity = final_state.get("severity", "LOW")
        incident.confidence_score = final_state.get("detector_confidence", 0.0)
        incident.execution_permitted = False

        record_audit_event(
            db,
            incident_id=incident.id,
            actor=actor,
            actor_role=actor_role,
            action="INCIDENT_FALSE_POSITIVE_CLOSED",
            resource_type="incident",
            resource_id=incident.id,
            details={"rationale": final_state.get("detector_rationale", "")},
        )
        db.commit()
        db.refresh(incident)
        return {
            "incident_id": incident.id,
            "status": incident.status,
            "execution_permitted": False,
            "false_positive": True,
            "agent_runs_count": len(final_state.get("agent_runs", [])),
        }

    # Persist Evidence
    for item in final_state.get("evidence_items", []):
        db.add(
            Evidence(
                id=item["id"],
                incident_id=incident.id,
                source=item["source"],
                event_time=_parse_dt(item.get("event_time")),
                content=item["content"],
                method=item["method"],
                content_hash=item["content_hash"],
                trust_level=item["trust_level"],
                evidence_role=item.get("evidence_role", "CONTEXT"),
                is_synthetic=item.get("is_synthetic", True),
                injection_detected=item.get("injection_detected", False),
                injection_flags=item.get("injection_flags", []),
                metadata_json=item.get("metadata_json", {}),
            )
        )
        if item.get("injection_detected"):
            record_audit_event(
                db,
                incident_id=incident.id,
                actor="security_guard",
                actor_role="system",
                action="PROMPT_INJECTION_NEUTRALIZED",
                resource_type="evidence",
                resource_id=item["id"],
                status="FLAGGED_INJECTION",
                details={"flags": item.get("injection_flags", []), "source": item["source"]},
            )

    # Persist Hypotheses
    for hyp in final_state.get("hypotheses", []):
        db.add(
            Hypothesis(
                id=hyp["id"],
                incident_id=incident.id,
                title=hyp["title"],
                category=hyp["category"],
                description=hyp["description"],
                supporting_criteria=hyp.get("supporting_criteria", []),
                refuting_criteria=hyp.get("refuting_criteria", []),
                supporting_evidence_ids=hyp.get("supporting_evidence_ids", []),
                refuting_evidence_ids=hyp.get("refuting_evidence_ids", []),
                status=hyp["status"],
                score=hyp.get("score", 0.0),
                rationale=hyp.get("rationale", ""),
            )
        )

    # Persist Timeline
    for t in final_state.get("timeline_events", []):
        db.add(
            TimelineEvent(
                id=t["id"],
                incident_id=incident.id,
                sequence_order=t["sequence_order"],
                event_time=_parse_dt(t.get("event_time")),
                component=t["component"],
                event_type=t["event_type"],
                severity=t["severity"],
                summary=t["summary"],
                evidence_id=t.get("evidence_id"),
                is_earliest_abnormality=t.get("is_earliest_abnormality", False),
                is_synthetic=t.get("is_synthetic", True),
            )
        )

    # Persist Dependencies
    for edge in final_state.get("dependency_edges", []):
        db.add(
            DependencyEdge(
                incident_id=incident.id,
                edge_type=edge.get("edge_type", "FLOWS_TO"),
                source_node=edge["source_node"],
                target_node=edge["target_node"],
                source_status=edge.get("source_status", "UNKNOWN"),
                target_status=edge.get("target_status", "UNKNOWN"),
                metadata_json=edge.get("metadata_json", {}),
            )
        )

    # Persist Diagnosis
    diag = final_state.get("diagnosis", {})
    if diag:
        db.add(
            Diagnosis(
                incident_id=incident.id,
                status=diag.get("status", "INCONCLUSIVE"),
                root_cause_statement=diag.get("root_cause_statement", ""),
                causal_chain=diag.get("causal_chain", []),
                rejected_hypotheses=diag.get("rejected_hypotheses", []),
                missing_evidence=diag.get("missing_evidence", []),
                cited_evidence_ids=diag.get("cited_evidence_ids", []),
                confidence_score=diag.get("confidence_score", 0.0),
                confidence_breakdown=diag.get("confidence_breakdown", {}),
                unresolved_contradictions=diag.get("unresolved_contradictions", 0),
                is_validated=bool(diag.get("is_validated", False)),
                validation_notes=diag.get("validation_notes", ""),
            )
        )

    # Persist Recommendations (if any — always empty when inconclusive)
    for rec in final_state.get("recommendations", []):
        db.add(
            Recommendation(
                id=rec["id"],
                incident_id=incident.id,
                action=rec["action"],
                rationale=rec["rationale"],
                preconditions=rec.get("preconditions", []),
                impact=rec.get("impact", {}),
                risk=rec.get("risk", {}),
                validation=rec.get("validation", {}),
                success_criteria=rec.get("success_criteria", []),
                rollback=rec.get("rollback", {}),
                rollback_triggers=rec.get("rollback_triggers", []),
                supporting_evidence_ids=rec.get("supporting_evidence_ids", []),
                execution_permitted=False,
            )
        )

    # Persist Approval Package if generated
    pkg = final_state.get("approval_package", {})
    if pkg and pkg.get("status"):
        db.add(
            ApprovalPackage(
                id=pkg["id"],
                incident_id=incident.id,
                status=pkg["status"],
                summary=pkg["summary"],
                execution_permitted=False,
                disclaimer=pkg["disclaimer"],
                package_json=pkg["package_json"],
                package_markdown=pkg["package_markdown"],
                is_synthetic=incident.is_synthetic,
            )
        )

    incident.severity = final_state.get("severity", incident.severity)
    incident.failure_domain = final_state.get("failure_domain", incident.failure_domain)
    incident.confidence_score = diag.get("confidence_score", 0.0) if diag else None
    incident.execution_permitted = False

    if diag.get("status") == "INCONCLUSIVE":
        incident.status = "INCONCLUSIVE"
    elif pkg and pkg.get("status"):
        incident.status = pkg["status"]
    elif diag.get("is_validated"):
        incident.status = "PENDING_HUMAN_APPROVAL"

    record_audit_event(
        db,
        incident_id=incident.id,
        actor=actor,
        actor_role=actor_role,
        action="INVESTIGATION_COMPLETED",
        resource_type="incident",
        resource_id=incident.id,
        details={
            "diagnosis_status": diag.get("status"),
            "confidence_score": diag.get("confidence_score"),
            "evidence_count": len(final_state.get("evidence_items", [])),
            "investigation_passes": final_state.get("investigation_pass", 1),
            "execution_permitted": False,
        },
    )
    db.commit()
    db.refresh(incident)

    return {
        "incident": {
            "id": incident.id,
            "status": incident.status,
            "severity": incident.severity,
            "failure_domain": incident.failure_domain,
            "confidence_score": incident.confidence_score,
            "execution_permitted": False,
        },
        "diagnosis": diag,
        "evidence_count": len(final_state.get("evidence_items", [])),
        "investigation_passes": final_state.get("investigation_pass", 1),
        "agent_runs_count": len(final_state.get("agent_runs", [])),
    }
