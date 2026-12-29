"""Typed shared state for the 10-agent LangGraph investigation pipeline."""

from typing import Any, TypedDict


class InvestigationState(TypedDict, total=False):
    incident_id: str
    scenario_id: str | None
    actor: str
    actor_role: str
    is_synthetic: bool
    execution_permitted: bool  # Permanently False

    # Raw input & telemetry access scope
    raw_signal: dict[str, Any]
    telemetry_bundle: dict[str, Any]

    # Agent 1: Signal Observer
    normalized_signal: dict[str, Any]

    # Agent 2: Incident Detector
    is_false_positive: bool
    severity: str
    failure_domain: str
    detector_confidence: float
    detector_rationale: str

    # Agent 3: Hypothesis Generator
    hypotheses: list[dict[str, Any]]

    # Agent 4: Evidence Investigator
    investigation_pass: int  # 1 = initial, 2 = retry 1, 3 = retry 2 (max 2 retries)
    evidence_items: list[dict[str, Any]]

    # Agent 5: Timeline Reconstructor
    timeline_events: list[dict[str, Any]]
    earliest_abnormality: dict[str, Any] | None
    timeline_consistency: float

    # Agent 6: Dependency Analyst
    dependency_edges: list[dict[str, Any]]
    dependency_node_states: dict[str, str]
    suspected_origin_nodes: list[str]
    graph_metrics: dict[str, Any]

    # Agent 7: Root Cause Intelligence
    diagnosis: dict[str, Any]

    # Agent 8: Evidence Validator
    validation_decision: str  # VALIDATED | RETRY_EVIDENCE | INCONCLUSIVE
    validation_notes: str
    invalid_evidence_ids: list[str]

    # Agent 9: Remediation Advisor
    recommendations: list[dict[str, Any]]

    # Agent 10: Approval Package Generator
    approval_package: dict[str, Any]

    # Observability & audit traces accumulated in state
    agent_runs: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    audit_events: list[dict[str, Any]]
