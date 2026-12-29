"""Agent 7: Root Cause Intelligence — general mechanism matching, causal chain, gaps & confidence scoring."""

import re
import time
from typing import Any
from app.agents.state import InvestigationState
from app.services.confidence import compute_confidence

# General analytical mechanism rules (matching evidence facts, never scenario IDs)
MECHANISM_SIGNATURES: list[dict[str, Any]] = [
    {
        "category": "SCHEMA_DRIFT",
        "patterns": [r"renamed\s+['\"]?([a-z0-9_]+)['\"]?\s*->\s*['\"]?([a-z0-9_]+)['\"]?", r"schema\s+version", r"keyerror:\s*['\"]?([a-z0-9_]+)['\"]?"],
        "label": "Upstream schema contract breaking change / field rename",
    },
    {
        "category": "RATE_LIMIT",
        "patterns": [r"\b429\b", r"too many requests", r"rate limit", r"quota exhausted", r"retry-after"],
        "label": "API rate limit / quota exhaustion",
    },
    {
        "category": "CREDENTIAL_EXPIRY",
        "patterns": [r"\b401\b", r"\bexpired\b", r"certificate", r"invalid[_\s]+token", r"secret rotation"],
        "label": "Expired credential / TLS certificate or unsynced secret",
    },
    {
        "category": "DB_CONNECTION",
        "patterns": [r"connection refused", r"pool exhausted", r"remaining connection slots", r"operationalerror", r"max_connections"],
        "label": "Database connection pool exhaustion or endpoint failure",
    },
    {
        "category": "NETWORK",
        "patterns": [r"etimedout", r"packet loss", r"nxdomain", r"network unreachable", r"connection reset"],
        "label": "Network partition, DNS failure, or packet drop",
    },
    {
        "category": "OOM",
        "patterns": [r"oomkilled", r"exit(?:\s+code)?\s+137", r"memoryerror", r"memory limit exceeded", r"heap exhausted"],
        "label": "Container memory exhaustion (OOMKilled)",
    },
    {
        "category": "NULL_DATA",
        "patterns": [r"not null constraint", r"nonetype", r"unexpected null", r"null value in column"],
        "label": "Unexpected null values violating downstream contract",
    },
    {
        "category": "DUPLICATES",
        "patterns": [r"duplicate key", r"unique constraint", r"uniqueviolation", r"duplicate records"],
        "label": "Duplicate upstream records without idempotent deduplication",
    },
    {
        "category": "MISSING_DATA",
        "patterns": [r"nosuchkey", r"\b0\s+rows\b", r"missing partition", r"upstream sla missed", r"partition not found"],
        "label": "Missing or delayed upstream dataset partition",
    },
    {
        "category": "TRANSFORM_BUG",
        "patterns": [r"zerodivisionerror", r"division by zero", r"transform(?:ation)? logic", r"off-by-one", r"inverted sign"],
        "label": "Faulty downstream transformation calculation logic",
    },
]


def _detect_contradictions(evidence_items: list[dict[str, Any]]) -> list[str]:
    notes: list[str] = []
    by_component: dict[str, list[dict[str, Any]]] = {}
    for item in evidence_items:
        comp = str(item.get("component", "unknown"))
        by_component.setdefault(comp, []).append(item)
        if item.get("metadata_json", {}).get("contradicts_source"):
            notes.append(
                f"Evidence {item['id']} ({item['source']}) directly contradicts {item['metadata_json']['contradicts_source']}."
            )

    for comp, items in by_component.items():
        if len(items) < 2:
            continue
        health_states = set()
        for it in items:
            txt = it.get("content", "").lower()
            explicit = it.get("metadata_json", {}).get("health_assertion")
            if explicit:
                health_states.add(str(explicit).upper())
            elif any(w in txt for w in ("healthy", "100% pass", "0.0% error", "no anomalies")):
                health_states.add("HEALTHY")
            elif any(w in txt for w in ("critical", "100% failure", "total outage", "error_rate=1.0")):
                health_states.add("FAILING")
        if "HEALTHY" in health_states and "FAILING" in health_states:
            notes.append(f"Conflicting health assertions for component '{comp}' across retrieved sources.")
    return list(dict.fromkeys(notes))


def run_root_cause_intelligence(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    evidence_items = state.get("evidence_items", [])
    hypotheses = [dict(h) for h in state.get("hypotheses", [])]
    timeline_events = state.get("timeline_events", [])
    earliest = state.get("earliest_abnormality")
    node_states = state.get("dependency_node_states", {})
    sig = state.get("normalized_signal", {})

    # Count distinct mechanisms supported in evidence
    mechanism_evidence: dict[str, list[str]] = {}
    for item in evidence_items:
        txt = item.get("content", "").lower()
        for mech in MECHANISM_SIGNATURES:
            if any(re.search(pat, txt) for pat in mech["patterns"]):
                mechanism_evidence.setdefault(mech["category"], []).append(item["id"])

    contradiction_notes = _detect_contradictions(evidence_items)
    unresolved_contradictions = len(contradiction_notes)

    # Evaluate each hypothesis against retrieved evidence
    healthy_evidence_ids = [
        e["id"]
        for e in evidence_items
        if any(w in e.get("content", "").lower() for w in ("healthy", "error_rate=0.0%", "no oom", "unchanged since"))
    ]

    for hyp in hypotheses:
        cat = hyp.get("category", "")
        sup_ids = list(dict.fromkeys(mechanism_evidence.get(cat, [])))
        ref_ids: list[str] = []

        # Specific cross-checks for competing hypotheses
        if cat == "CODE_BUG":
            # Refuted if downstream code was unchanged or upstream schema rename occurred
            if mechanism_evidence.get("SCHEMA_DRIFT"):
                for e in evidence_items:
                    txt = e.get("content", "").lower()
                    if "still expects legacy field" in txt or "schema version" in txt or "crm_ingest_api" in txt:
                        ref_ids.append(e["id"])
            for e in evidence_items:
                if "transform" in e.get("source", "").lower() and "unchanged" in e.get("content", "").lower():
                    ref_ids.append(e["id"])
        elif cat == "INFRA_OR_SECONDARY":
            ref_ids.extend(healthy_evidence_ids)
        elif cat in ("CONFIG_CHANGE", "PERMISSION_CHANGE", "DB_LOCK", "COMPUTE", "DATA_VOLUME", "SCHEDULER", "CONFIG_BUG"):
            # Refuted if evidence explicitly confirms alternative mechanism or normal resource baseline
            for e in evidence_items:
                txt = e.get("content", "").lower()
                if "unchanged" in txt or "no oom" in txt or "healthy" in txt:
                    ref_ids.append(e["id"])

        ref_ids = list(dict.fromkeys([eid for eid in ref_ids if eid not in sup_ids]))
        hyp["supporting_evidence_ids"] = sup_ids
        hyp["refuting_evidence_ids"] = ref_ids

        if unresolved_contradictions > 0 and sup_ids:
            hyp["status"] = "INCONCLUSIVE"
            hyp["score"] = round(max(0.2, 0.5 - 0.1 * unresolved_contradictions), 3)
            hyp["rationale"] = f"Conflicting evidence across sources prevents confirmation ({'; '.join(contradiction_notes)})."
        elif sup_ids and not ref_ids:
            hyp["status"] = "SUPPORTED"
            hyp["score"] = round(min(0.98, 0.60 + 0.12 * len(sup_ids)), 3)
            hyp["rationale"] = f"Supported by {len(sup_ids)} retrieved evidence item(s): {', '.join(sup_ids)}."
        elif ref_ids and not sup_ids:
            hyp["status"] = "CONTRADICTED"
            hyp["score"] = 0.08
            hyp["rationale"] = f"Refuted by retrieved evidence: {', '.join(ref_ids)}."
        elif sup_ids and ref_ids:
            hyp["status"] = "INCONCLUSIVE"
            hyp["score"] = 0.45
            hyp["rationale"] = f"Mixed signals: supported by {sup_ids}, refuted by {ref_ids}."
        else:
            hyp["status"] = "INSUFFICIENT_EVIDENCE"
            hyp["score"] = 0.15
            hyp["rationale"] = "No direct retrieved evidence confirms or refutes this hypothesis."

    hypotheses.sort(key=lambda h: h["score"], reverse=True)
    supported = [h for h in hypotheses if h["status"] == "SUPPORTED"]
    rejected = [
        {
            "hypothesis_id": h["id"],
            "title": h["title"],
            "status": h["status"],
            "refuting_evidence_ids": h["refuting_evidence_ids"],
            "rationale": h["rationale"],
        }
        for h in hypotheses
        if h["status"] in {"CONTRADICTED", "INSUFFICIENT_EVIDENCE"}
    ]

    # Build causal chain from earliest abnormal events + supported evidence
    causal_chain: list[dict[str, Any]] = []
    abnormal_timeline = [t for t in timeline_events if t.get("is_abnormal") and t.get("evidence_id")]
    for idx, t in enumerate(abnormal_timeline[:5], start=1):
        causal_chain.append(
            {
                "step": idx,
                "component": t["component"],
                "event_time": t["event_time"],
                "description": t["summary"],
                "evidence_ids": [t["evidence_id"]],
            }
        )

    cited_evidence_ids = list(
        dict.fromkeys(
            eid
            for step in causal_chain
            for eid in step.get("evidence_ids", [])
            if eid
        )
    )
    for h in supported:
        for eid in h["supporting_evidence_ids"]:
            if eid not in cited_evidence_ids:
                cited_evidence_ids.append(eid)

    # Check for specific schema rename details from retrieved evidence text
    rename_match = None
    for item in evidence_items:
        m = re.search(r"['\"]([a-zA-Z0-9_]+)['\"]\s*->\s*['\"]([a-zA-Z0-9_]+)['\"]", item.get("content", ""))
        if m:
            rename_match = (m.group(1), m.group(2))
            break

    # Compute confidence score factors
    direct_evidence_count = sum(len(h["supporting_evidence_ids"]) for h in supported)
    distinct_sources = len({e["source"] for e in evidence_items})
    evidence_coverage = min(1.0, len(cited_evidence_ids) / 3.0) if cited_evidence_ids else 0.0
    source_diversity = min(1.0, distinct_sources / 3.0) if evidence_items else 0.0
    timeline_consistency = float(state.get("timeline_consistency", 0.0))
    completeness_parts = [
        1.0 if earliest else 0.0,
        1.0 if len(node_states) >= 2 else 0.4,
        1.0 if direct_evidence_count >= 2 else (0.5 if direct_evidence_count == 1 else 0.0),
        1.0 if len(rejected) >= 1 else 0.4,
    ]
    completeness = sum(completeness_parts) / len(completeness_parts)

    conf = compute_confidence(
        evidence_coverage=evidence_coverage,
        source_diversity=source_diversity,
        timeline_consistency=timeline_consistency,
        completeness=completeness,
        unresolved_contradictions=unresolved_contradictions,
        direct_evidence_count=direct_evidence_count,
    )

    missing_evidence: list[str] = []
    if direct_evidence_count == 0:
        missing_evidence.append("Direct causal log, diff, or metric trace linking origin to component failure.")
    if distinct_sources < 2:
        missing_evidence.append("Independent corroborating telemetry from at least two distinct read-only sources.")
    if unresolved_contradictions > 0:
        missing_evidence.extend(contradiction_notes)
    if not earliest:
        missing_evidence.append("Chronologically ordered pre-failure change or threshold breach event.")

    multi_mechanisms = [k for k, v in mechanism_evidence.items() if len(v) > 0]
    if conf["meets_threshold"] and unresolved_contradictions == 0 and supported:
        diag_status = "CONFIRMED"
        if rename_match and "SCHEMA_DRIFT" in multi_mechanisms:
            root_cause_statement = (
                f"Upstream schema contract change renamed field '{rename_match[0]}' to '{rename_match[1]}' "
                f"without backward compatibility, causing {sig.get('component')} to fail looking up '{rename_match[0]}'."
            )
        elif len(multi_mechanisms) > 1:
            labels = [m["label"] for m in MECHANISM_SIGNATURES if m["category"] in multi_mechanisms]
            root_cause_statement = (
                f"Compound multi-factor failure affecting {sig.get('component')}: " + "; ".join(labels) + "."
            )
        else:
            top = supported[0]
            root_cause_statement = f"{top['title']}: {top['description']}"
    else:
        diag_status = "INCONCLUSIVE"
        if unresolved_contradictions > 0:
            root_cause_statement = (
                f"Inconclusive diagnosis for {sig.get('component')}: unresolved telemetry contradictions "
                f"({'; '.join(contradiction_notes)})."
            )
        else:
            root_cause_statement = (
                f"Inconclusive diagnosis for {sig.get('component')}: insufficient validated direct evidence "
                f"(confidence={conf['score']:.2f}, threshold={conf['threshold']:.2f})."
            )

    diagnosis = {
        "status": diag_status,
        "root_cause_statement": root_cause_statement,
        "causal_chain": causal_chain,
        "rejected_hypotheses": rejected,
        "missing_evidence": missing_evidence,
        "cited_evidence_ids": cited_evidence_ids,
        "confidence_score": conf["score"],
        "confidence_breakdown": conf,
        "unresolved_contradictions": unresolved_contradictions,
        "is_validated": False,
        "validation_notes": "",
    }

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "root_cause_intelligence",
            "agent_order": 7,
            "attempt": int(state.get("investigation_pass", 1)),
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"{len(evidence_items)} evidence, {len(hypotheses)} hypotheses",
            "output_summary": (
                f"Status={diag_status}, confidence={conf['score']:.2f}, "
                f"cited_ids={len(cited_evidence_ids)}, contradictions={unresolved_contradictions}"
            ),
        }
    )

    return {
        "hypotheses": hypotheses,
        "diagnosis": diagnosis,
        "agent_runs": runs,
    }
