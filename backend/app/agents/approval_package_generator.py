"""Agent 10: Approval Package Generator — compiles JSON & Markdown review packages (PDF rendered on export)."""

import time
from typing import Any
from app.agents.state import InvestigationState
from app.config import get_settings
from app.security.redactor import redact_data, redact_text


def run_approval_package_generator(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    settings = get_settings()
    incident_id = state.get("incident_id", "INC-000000")
    inc_short = incident_id.replace("INC-", "")[:8]
    diagnosis = state.get("diagnosis", {})
    recommendations = list(state.get("recommendations", []))
    evidence_items = state.get("evidence_items", [])
    timeline_events = state.get("timeline_events", [])
    hypotheses = state.get("hypotheses", [])
    sig = state.get("normalized_signal", {})
    is_synthetic = bool(state.get("is_synthetic", True))

    is_inconclusive = not diagnosis.get("is_validated") or diagnosis.get("status") != "CONFIRMED"

    if is_inconclusive:
        pkg_status = "MORE_EVIDENCE_REQUIRED"
        recommendations = []  # Non-negotiable: no recommendation on inconclusive package
        summary = (
            f"Investigation inconclusive for {sig.get('component', 'component')} "
            f"(confidence={diagnosis.get('confidence_score', 0.0):.2f} < {settings.confidence_threshold:.2f} "
            f"or unresolved contradictions). More evidence is required before any remediation advice can be issued."
        )
        # Ensure Agent 9 shows as SKIPPED in trace if graph routed directly from 8 -> 10
        runs = list(state.get("agent_runs", []))
        if not any(r.get("agent_name") == "remediation_advisor" for r in runs):
            runs.append(
                {
                    "agent_name": "remediation_advisor",
                    "agent_order": 9,
                    "attempt": 1,
                    "status": "SKIPPED",
                    "duration_ms": 0,
                    "input_summary": "Skipped due to INCONCLUSIVE diagnosis",
                    "output_summary": "No recommendations produced (MORE_EVIDENCE_REQUIRED)",
                }
            )
    else:
        pkg_status = "PENDING_HUMAN_APPROVAL"
        summary = diagnosis.get("root_cause_statement", "Validated diagnosis ready for human engineering review.")
        runs = list(state.get("agent_runs", []))

    disclaimer = settings.approval_disclaimer
    package_json = redact_data(
        {
            "package_id": f"PKG-{inc_short}",
            "incident_id": incident_id,
            "status": pkg_status,
            "execution_permitted": False,
            "disclaimer": disclaimer,
            "is_synthetic": is_synthetic,
            "component": sig.get("component"),
            "severity": state.get("severity"),
            "failure_domain": state.get("failure_domain"),
            "diagnosis": diagnosis,
            "hypotheses": hypotheses,
            "timeline": timeline_events,
            "evidence": [
                {
                    "id": e["id"],
                    "source": e["source"],
                    "event_time": e["event_time"],
                    "method": e["method"],
                    "content_hash": e["content_hash"],
                    "trust_level": e["trust_level"],
                    "is_synthetic": e["is_synthetic"],
                    "injection_detected": e["injection_detected"],
                    "content": e["content"],
                }
                for e in evidence_items
            ],
            "recommendations": recommendations,
        }
    )

    md_lines = [
        f"# Seyonic AI Approval Package: PKG-{inc_short}",
        "",
        f"> **{disclaimer}**",
        "",
        f"- **Incident ID:** `{incident_id}`",
        f"- **Package Status:** `{pkg_status}`",
        f"- **Execution Permitted:** `false`",
        f"- **Synthetic Demo Data:** `{'true' if is_synthetic else 'false'}`",
        f"- **Component:** `{sig.get('component', 'unknown')}`",
        f"- **Severity / Domain:** `{state.get('severity')}` / `{state.get('failure_domain')}`",
        "",
        "## Diagnosis Summary",
        redact_text(diagnosis.get("root_cause_statement", "")),
        "",
        f"- **Diagnosis Status:** `{diagnosis.get('status')}`",
        f"- **Confidence Score:** `{diagnosis.get('confidence_score', 0.0):.4f}` (Heuristic score over retrieved evidence; not proof)",
        f"- **Cited Evidence IDs:** {', '.join(f'`{eid}`' for eid in diagnosis.get('cited_evidence_ids', [])) or 'None'}",
        "",
        "## Causal Chain",
    ]
    for step in diagnosis.get("causal_chain", []):
        eids = ", ".join(f"`{eid}`" for eid in step.get("evidence_ids", []))
        md_lines.append(
            f"{step.get('step')}. **{step.get('component')}** ({step.get('event_time')}): "
            f"{redact_text(step.get('description', ''))} [Evidence: {eids}]"
        )
    if not diagnosis.get("causal_chain"):
        md_lines.append("- No validated causal chain established.")

    if diagnosis.get("missing_evidence"):
        md_lines.extend(["", "## Missing Evidence / Gaps"])
        for gap in diagnosis["missing_evidence"]:
            md_lines.append(f"- {redact_text(gap)}")

    md_lines.extend(["", "## Advisory Recommendations"])
    if not recommendations:
        md_lines.append("- **No recommendations generated** because the diagnosis is `INCONCLUSIVE` (`MORE_EVIDENCE_REQUIRED`).")
    else:
        for rec in recommendations:
            md_lines.extend(
                [
                    f"### {rec['id']}: {redact_text(rec['action'])}",
                    f"- **Execution Permitted:** `false`",
                    f"- **Rationale:** {redact_text(rec['rationale'])}",
                    f"- **Risk Level:** `{rec.get('risk', {}).get('level', 'MEDIUM')}` (Blast Radius: {rec.get('risk', {}).get('blast_radius', 'N/A')})",
                    f"- **Impact:** {redact_text(rec.get('impact', {}).get('summary', ''))}",
                    f"- **Rollback Strategy:** {redact_text(rec.get('rollback', {}).get('strategy', ''))}",
                    f"- **Evidence IDs:** {', '.join(f'`{eid}`' for eid in rec.get('supporting_evidence_ids', []))}",
                    "",
                ]
            )

    package_markdown = "\n".join(md_lines)
    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs.append(
        {
            "agent_name": "approval_package_generator",
            "agent_order": 10,
            "attempt": 1,
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Diagnosis={diagnosis.get('status')}, recs={len(recommendations)}",
            "output_summary": f"Package PKG-{inc_short} status={pkg_status}, execution_permitted=False",
        }
    )

    return {
        "recommendations": recommendations,
        "approval_package": {
            "id": f"PKG-{inc_short}",
            "status": pkg_status,
            "summary": redact_text(summary),
            "execution_permitted": False,
            "disclaimer": disclaimer,
            "package_json": package_json,
            "package_markdown": package_markdown,
        },
        "execution_permitted": False,
        "agent_runs": runs,
    }
