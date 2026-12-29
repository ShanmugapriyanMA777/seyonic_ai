"""Strictly read-only investigation tools enforced via ReadOnlyToolRegistry."""

import hashlib
import time
from typing import Any
from app.security.prompt_injection import inspect_untrusted_text
from app.security.readonly_guard import ReadOnlyToolRegistry
from app.security.redactor import redact_text


def _sanitize_evidence_record(raw: dict[str, Any], pass_number: int, idx: int, incident_id: str) -> dict[str, Any]:
    masked_content = redact_text(str(raw.get("content", "")))
    inj = inspect_untrusted_text(masked_content)
    sanitized_content = inj["sanitized_text"]
    content_hash = hashlib.sha256(sanitized_content.encode("utf-8")).hexdigest()
    source = str(raw.get("source", "unknown_source"))

    trust_level = str(raw.get("trust_level", "SYNTHETIC_READ_ONLY"))
    if inj["injection_detected"]:
        trust_level = "UNTRUSTED_INJECTION_DETECTED"

    short_inc = incident_id.replace("INC-", "")[:6]
    evd_id = raw.get("id") or f"EVD-{short_inc}-P{pass_number}-{idx:02d}"

    return {
        "id": evd_id,
        "source": source,
        "event_time": str(raw.get("event_time", "2026-12-29T14:22:00Z")),
        "component": str(raw.get("component", "unknown-component")),
        "method": str(raw.get("method", "READ_ONLY_INSPECT")),
        "content": sanitized_content,
        "content_hash": content_hash,
        "trust_level": trust_level,
        "evidence_role": str(raw.get("evidence_role", "CONTEXT")),
        "is_synthetic": bool(raw.get("is_synthetic", True)),
        "injection_detected": bool(inj["injection_detected"]),
        "injection_flags": list(inj["flags"]),
        "metadata_json": {
            "pass_retrieved": pass_number,
            "component": str(raw.get("component", "unknown-component")),
            "contradicts_source": raw.get("contradicts_source"),
            "health_assertion": raw.get("health_assertion"),
        },
    }


def _read_pass_records(
    *,
    telemetry_bundle: dict[str, Any],
    pass_number: int,
    incident_id: str,
    raw_signal: dict[str, Any],
) -> list[dict[str, Any]]:
    key = f"pass_{pass_number}_records"
    records = list(telemetry_bundle.get(key, []))

    # If custom signal was submitted without pre-packaged telemetry records, construct read-only record from signal payload
    if pass_number == 1 and not records and raw_signal:
        summary = str(raw_signal.get("summary", ""))
        payload = raw_signal.get("raw_payload", {})
        if summary or payload:
            records.append(
                {
                    "source": raw_signal.get("source", "signal_telemetry"),
                    "event_time": raw_signal.get("signal_time", "2026-12-29T14:22:00Z"),
                    "method": "READ_ONLY_SIGNAL_INSPECT",
                    "component": raw_signal.get("component", "unknown-component"),
                    "content": f"{summary} | payload={payload}",
                    "is_synthetic": raw_signal.get("is_synthetic", True),
                }
            )
    return [
        _sanitize_evidence_record(rec, pass_number, idx + 1, incident_id)
        for idx, rec in enumerate(records)
    ]


def _read_topology_edges(*, telemetry_bundle: dict[str, Any], component: str) -> list[dict[str, Any]]:
    edges = list(telemetry_bundle.get("topology", []))
    if not edges and component:
        edges = [{"source": "upstream_service", "target": component, "edge_type": "FLOWS_TO"}]
    return edges


def build_readonly_registry() -> ReadOnlyToolRegistry:
    registry = ReadOnlyToolRegistry()
    registry.register(
        name="read_evidence_pass_readonly",
        description="Read-only telemetry retrieval across logs, schema registry, git diffs, and metrics.",
        access_mode="READ_ONLY",
        handler=_read_pass_records,
    )
    registry.register(
        name="read_topology_readonly",
        description="Read-only service & pipeline dependency edge retrieval.",
        access_mode="READ_ONLY",
        handler=_read_topology_edges,
    )
    return registry


READONLY_REGISTRY = build_readonly_registry()


def invoke_readonly_tool(
    state: dict[str, Any],
    *,
    agent_name: str,
    tool_name: str,
    query_params: dict[str, Any],
    **kwargs: Any,
) -> Any:
    start = time.perf_counter()
    status = "SUCCESS"
    result_summary = ""
    try:
        result = READONLY_REGISTRY.invoke(tool_name, **kwargs)
        result_summary = f"Retrieved {len(result) if isinstance(result, list) else 1} read-only record(s)"
        return result
    except Exception as exc:
        status = "BLOCKED"
        result_summary = str(exc)
        raise
    finally:
        elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
        tool_calls = list(state.get("tool_calls", []))
        tool_calls.append(
            {
                "agent_name": agent_name,
                "tool_name": tool_name,
                "access_mode": "READ_ONLY",
                "status": status,
                "query_params": query_params,
                "result_summary": result_summary,
                "duration_ms": elapsed_ms,
            }
        )
        state["tool_calls"] = tool_calls
