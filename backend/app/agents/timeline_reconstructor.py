"""Agent 5: Timeline Reconstructor — chronological event ordering and earliest abnormality detection."""

import time
from datetime import datetime, timezone
from typing import Any
from app.agents.state import InvestigationState


def _parse_iso(ts: str) -> datetime:
    cleaned = str(ts).strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return datetime.now(timezone.utc)


def _classify_event(item: dict[str, Any]) -> tuple[str, str, bool]:
    content = str(item.get("content", "")).lower()
    source = str(item.get("source", "")).lower()
    if any(w in content for w in ("healthy", "unchanged", "nominal", "0.0% error", "no oom")):
        return "HEALTHY_BASELINE", "INFO", False
    if any(w in source for w in ("diff", "commit", "schema", "config", "deploy")) or any(
        w in content for w in ("renamed", "commit", "published", "deployed", "rotated", "modified")
    ):
        return "CHANGE_OR_DEPLOY", "HIGH", True
    if any(
        w in content
        for w in (
            "error",
            "keyerror",
            "failed",
            "429",
            "401",
            "503",
            "504",
            "oom",
            "refused",
            "timeout",
            "breached",
            "null",
            "duplicate",
            "0 rows",
            "packet loss",
            "expired",
            "nosuchkey",
            "uniqueviolation",
            "exceeded",
            "exhausted",
            "etimedout",
        )
    ):
        return "ERROR_OR_FAILURE", "CRITICAL", True
    return "OBSERVATION", "INFO", False


def run_timeline_reconstructor(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    evidence_items = state.get("evidence_items", [])
    sig = state.get("normalized_signal", {})
    inc_short = state.get("incident_id", "INC").replace("INC-", "")[:6]

    events: list[dict[str, Any]] = []
    for item in evidence_items:
        etype, sev, is_abnormal = _classify_event(item)
        dt = _parse_iso(item.get("event_time", ""))
        events.append(
            {
                "dt": dt,
                "event_time": dt.isoformat(),
                "component": item.get("component") or item.get("metadata_json", {}).get("component", "unknown"),
                "event_type": etype,
                "severity": sev,
                "summary": item.get("content", "")[:240],
                "evidence_id": item["id"],
                "is_abnormal": is_abnormal,
                "is_earliest_abnormality": False,
                "is_synthetic": bool(item.get("is_synthetic", True)),
            }
        )

    # Sort strictly chronologically
    events.sort(key=lambda e: e["dt"])

    earliest_abnormality = None
    for idx, ev in enumerate(events, start=1):
        ev["id"] = f"TML-{inc_short}-{idx:02d}"
        ev["sequence_order"] = idx
        if earliest_abnormality is None and ev["is_abnormal"]:
            ev["is_earliest_abnormality"] = True
            earliest_abnormality = {
                "id": ev["id"],
                "event_time": ev["event_time"],
                "component": ev["component"],
                "event_type": ev["event_type"],
                "summary": ev["summary"],
                "evidence_id": ev["evidence_id"],
            }
        ev.pop("dt", None)

    # Timeline consistency: 1.0 when >=2 events, earliest abnormality precedes or coincides with failure signal
    if len(events) == 0:
        consistency = 0.15
    elif earliest_abnormality is None:
        consistency = 0.40
    else:
        sig_dt = _parse_iso(sig.get("signal_time", ""))
        early_dt = _parse_iso(earliest_abnormality["event_time"])
        has_change_before_error = early_dt <= sig_dt
        consistency = 0.92 if (len(events) >= 3 and has_change_before_error) else 0.72 if has_change_before_error else 0.45

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "timeline_reconstructor",
            "agent_order": 5,
            "attempt": int(state.get("investigation_pass", 1)),
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"{len(evidence_items)} evidence items",
            "output_summary": (
                f"Ordered {len(events)} events; earliest_abnormality="
                f"{earliest_abnormality['component'] if earliest_abnormality else 'NONE'} "
                f"(consistency={consistency:.2f})"
            ),
        }
    )

    return {
        "timeline_events": events,
        "earliest_abnormality": earliest_abnormality,
        "timeline_consistency": round(consistency, 4),
        "agent_runs": runs,
    }
