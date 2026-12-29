"""Agent 4: Evidence Investigator — read-only evidence retrieval with hash, trust level & retry widening."""

import time
from typing import Any
from app.agents.state import InvestigationState
from app.agents.tools import invoke_readonly_tool


def run_evidence_investigator(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    current_pass = int(state.get("investigation_pass", 0)) + 1
    existing_evidence = list(state.get("evidence_items", []))
    existing_hashes = {item["content_hash"] for item in existing_evidence}

    sig = state.get("normalized_signal", {})
    incident_id = state.get("incident_id", "INC-000000")
    telemetry_bundle = state.get("telemetry_bundle", {})

    new_items = invoke_readonly_tool(
        state,
        agent_name="evidence_investigator",
        tool_name="read_evidence_pass_readonly",
        query_params={
            "incident_id": incident_id,
            "component": sig.get("component"),
            "pass_number": current_pass,
        },
        telemetry_bundle=telemetry_bundle,
        pass_number=current_pass,
        incident_id=incident_id,
        raw_signal=state.get("raw_signal", {}),
    )

    added_count = 0
    for item in new_items:
        if item["content_hash"] not in existing_hashes:
            existing_evidence.append(item)
            existing_hashes.add(item["content_hash"])
            added_count += 1

    # Also retrieve topology on pass 1 if not yet fetched
    topology = list(state.get("dependency_edges", []))
    if current_pass == 1:
        topology = invoke_readonly_tool(
            state,
            agent_name="evidence_investigator",
            tool_name="read_topology_readonly",
            query_params={"component": sig.get("component")},
            telemetry_bundle=telemetry_bundle,
            component=sig.get("component", "unknown-component"),
        )

    injection_count = sum(1 for e in existing_evidence if e.get("injection_detected"))

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "evidence_investigator",
            "agent_order": 4,
            "attempt": current_pass,
            "status": "COMPLETED" if current_pass == 1 else "LOOPED",
            "duration_ms": duration_ms,
            "input_summary": f"Read-only pass {current_pass} for {sig.get('component')}",
            "output_summary": (
                f"Pass {current_pass}: +{added_count} items (total {len(existing_evidence)}); "
                f"injections_flagged={injection_count}"
            ),
        }
    )

    return {
        "investigation_pass": current_pass,
        "evidence_items": existing_evidence,
        "dependency_edges": topology,
        "agent_runs": runs,
    }
