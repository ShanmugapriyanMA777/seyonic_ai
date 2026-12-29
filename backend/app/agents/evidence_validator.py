"""Agent 8: Evidence Validator — enforces evidence ID grounding, detects fabricated IDs, and routes retries/inconclusive."""

import time
from typing import Any
from app.agents.state import InvestigationState
from app.config import get_settings


def validate_diagnosis_evidence_ids(
    diagnosis: dict[str, Any],
    valid_evidence_ids: set[str],
) -> tuple[bool, list[str], list[str]]:
    """Verify every cited evidence ID exists in retrieved evidence; reject unknown IDs."""
    invalid_ids: list[str] = []
    issues: list[str] = []

    for eid in diagnosis.get("cited_evidence_ids", []):
        if eid not in valid_evidence_ids:
            invalid_ids.append(eid)

    for step in diagnosis.get("causal_chain", []):
        step_ids = step.get("evidence_ids", [])
        if not step_ids:
            issues.append(f"Causal chain step {step.get('step')} has no supporting evidence ID.")
        for eid in step_ids:
            if eid not in valid_evidence_ids:
                invalid_ids.append(eid)

    invalid_ids = list(dict.fromkeys(invalid_ids))
    if invalid_ids:
        issues.append(f"Rejected fabricated or unknown evidence IDs: {', '.join(invalid_ids)}")

    return len(issues) == 0, invalid_ids, issues


def run_evidence_validator(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    settings = get_settings()
    evidence_items = state.get("evidence_items", [])
    valid_ids = {item["id"] for item in evidence_items}
    diagnosis = dict(state.get("diagnosis", {}))
    current_pass = int(state.get("investigation_pass", 1))

    ids_ok, invalid_ids, issues = validate_diagnosis_evidence_ids(diagnosis, valid_ids)
    # Strip any invalid IDs defensively
    if invalid_ids:
        diagnosis["cited_evidence_ids"] = [
            eid for eid in diagnosis.get("cited_evidence_ids", []) if eid in valid_ids
        ]
        for step in diagnosis.get("causal_chain", []):
            step["evidence_ids"] = [eid for eid in step.get("evidence_ids", []) if eid in valid_ids]

    conf_score = float(diagnosis.get("confidence_score", 0.0))
    contradictions = int(diagnosis.get("unresolved_contradictions", 0))
    direct_count = int(diagnosis.get("confidence_breakdown", {}).get("direct_evidence_count", 0))
    has_causal_evidence = bool(diagnosis.get("causal_chain")) and all(
        bool(step.get("evidence_ids")) for step in diagnosis.get("causal_chain", [])
    )
    upstream_ancestors = state.get("graph_metrics", {}).get("upstream_ancestors", [])
    node_states = state.get("dependency_node_states", {})
    has_confirmed_upstream = any(
        node_states.get(anc) == "CONFIRMED" for anc in upstream_ancestors
    )
    has_change_event = any(
        t.get("event_type") == "CHANGE_OR_DEPLOY" for t in state.get("timeline_events", [])
    )
    needs_upstream_pass = bool(
        upstream_ancestors and (not has_confirmed_upstream or not has_change_event) and current_pass == 1
    )

    is_strong = (
        ids_ok
        and diagnosis.get("status") == "CONFIRMED"
        and conf_score >= settings.confidence_threshold
        and direct_count >= 1
        and contradictions == 0
        and has_causal_evidence
        and not needs_upstream_pass
    )

    if is_strong:
        validation_decision = "VALIDATED"
        diagnosis["is_validated"] = True
        diagnosis["validation_notes"] = (
            f"Validated {len(diagnosis.get('cited_evidence_ids', []))} retrieved evidence IDs; "
            f"confidence={conf_score:.2f} >= {settings.confidence_threshold:.2f}, 0 unresolved contradictions."
        )
    elif current_pass < 3:
        # Weak evidence returns to Agent 4 at most twice (pass 1 -> 2 -> 3)
        validation_decision = "RETRY_EVIDENCE"
        diagnosis["is_validated"] = False
        if conf_score < settings.confidence_threshold:
            issues.append(f"Confidence {conf_score:.2f} below threshold {settings.confidence_threshold:.2f}.")
        if direct_count == 0:
            issues.append("No direct causal evidence retrieved yet.")
        if contradictions > 0:
            issues.append(f"{contradictions} unresolved contradiction(s) require cross-source verification.")
        diagnosis["validation_notes"] = (
            f"Pass {current_pass} evidence insufficient; returning to Evidence Investigator (retry {current_pass}/2). "
            + " ".join(issues)
        )
    else:
        validation_decision = "INCONCLUSIVE"
        diagnosis["status"] = "INCONCLUSIVE"
        diagnosis["is_validated"] = False
        if conf_score < settings.confidence_threshold:
            issues.append(f"Confidence {conf_score:.2f} remained below {settings.confidence_threshold:.2f} after 2 retries.")
        if direct_count == 0:
            issues.append("No direct evidence found after 2 retries.")
        if contradictions > 0:
            issues.append(f"{contradictions} unresolved contradiction(s) remain.")
        diagnosis["validation_notes"] = (
            "Marked INCONCLUSIVE after maximum 2 evidence retries. Skipping Remediation Advisor; "
            "approval package will state MORE_EVIDENCE_REQUIRED. " + " ".join(issues)
        )

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "evidence_validator",
            "agent_order": 8,
            "attempt": current_pass,
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Validating pass {current_pass}, cited={len(diagnosis.get('cited_evidence_ids', []))}",
            "output_summary": f"Decision={validation_decision}; {diagnosis['validation_notes'][:140]}",
        }
    )

    return {
        "diagnosis": diagnosis,
        "validation_decision": validation_decision,
        "validation_notes": diagnosis["validation_notes"],
        "invalid_evidence_ids": invalid_ids,
        "agent_runs": runs,
    }
