"""Agent 1: Signal Observer — normalises signal source, timestamp, component, and redacted cues."""

import re
import time
from typing import Any
from app.agents.state import InvestigationState
from app.security.prompt_injection import inspect_untrusted_text
from app.security.redactor import redact_data, redact_text


def run_signal_observer(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    raw = state.get("raw_signal", {})
    summary = redact_text(str(raw.get("summary", "")))
    payload = redact_data(raw.get("raw_payload", {}))
    inj = inspect_untrusted_text(f"{summary} {payload}")

    combined_text = f"{inj['sanitized_text']} {payload}".lower()
    quoted_fields = re.findall(r"['\"]([a-zA-Z0-9_]+)['\"]", str(raw.get("summary", "")))
    http_codes = [int(c) for c in re.findall(r"\b(401|403|404|429|500|502|503|504)\b", combined_text)]

    inj_detected = bool(inj["injection_detected"] or raw.get("injection_detected", False))
    inj_flags = list(dict.fromkeys(list(inj["flags"]) + list(raw.get("injection_flags", []))))

    normalized = {
        "source": str(raw.get("source", "unknown_source")),
        "signal_time": str(raw.get("signal_time", "2026-12-29T14:22:09Z")),
        "component": str(raw.get("component", "unknown-component")),
        "signal_type": str(raw.get("signal_type", "alert")),
        "severity_hint": str(raw.get("severity_hint", "MEDIUM")).upper(),
        "summary": inj["sanitized_text"],
        "extracted_fields": quoted_fields[:10],
        "http_codes": http_codes,
        "error_rate": float(payload.get("error_rate", 0.0)) if isinstance(payload, dict) else 0.0,
        "recovered": bool(payload.get("recovered", False)) if isinstance(payload, dict) else False,
        "injection_detected": inj_detected,
        "injection_flags": inj_flags,
        "is_synthetic": bool(raw.get("is_synthetic", state.get("is_synthetic", True))),
    }

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "signal_observer",
            "agent_order": 1,
            "attempt": 1,
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Signal from {normalized['source']} on {normalized['component']}",
            "output_summary": (
                f"Normalized component={normalized['component']}, "
                f"severity_hint={normalized['severity_hint']}, injection={normalized['injection_detected']}"
            ),
        }
    )

    return {
        "normalized_signal": normalized,
        "execution_permitted": False,
        "agent_runs": runs,
    }
