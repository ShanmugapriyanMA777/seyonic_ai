"""Agent 9: Remediation Advisor — produces strictly non-executing advisory remediation plans."""

import re
import time
from typing import Any
from app.agents.state import InvestigationState


def _build_advisory_for_domain(
    *,
    domain: str,
    component: str,
    diagnosis: dict[str, Any],
    evidence_items: list[dict[str, Any]],
    graph_metrics: dict[str, Any],
    cited_ids: list[str],
    inc_short: str,
) -> list[dict[str, Any]]:
    downstream = graph_metrics.get("downstream_descendants", [])
    upstream = graph_metrics.get("upstream_ancestors", [])
    affected = sorted(set([component] + downstream))

    # Extract renamed fields if schema drift evidence exists
    old_field, new_field = "legacy_field", "updated_field"
    for item in evidence_items:
        m = re.search(r"['\"]([a-zA-Z0-9_]+)['\"]\s*->\s*['\"]([a-zA-Z0-9_]+)['\"]", item.get("content", ""))
        if m:
            old_field, new_field = m.group(1), m.group(2)
            break

    if domain == "SCHEMA_CONTRACT":
        return [
            {
                "id": f"REC-{inc_short}-01",
                "action": (
                    f"Update downstream consumer '{component}' mapping to accept '{new_field}' with a backward-compatible "
                    f"fallback for '{old_field}', and restore schema registry compatibility mode (BACKWARD_TRANSITIVE)."
                ),
                "rationale": (
                    f"Evidence ({', '.join(cited_ids)}) confirms upstream schema change renamed '{old_field}' to '{new_field}', "
                    f"causing KeyError in '{component}' while leaving unaffected branches healthy."
                ),
                "preconditions": [
                    f"Verify sample records in upstream stream contain '{new_field}' with expected string values.",
                    "Confirm schema registry owner approval for compatibility policy update.",
                    "Stage code change in pre-production replay using the failed batch slice.",
                ],
                "impact": {
                    "summary": f"Restores processing for {component} and downstream consumers ({', '.join(downstream) or 'none'}).",
                    "affected_components": affected,
                    "upstream_origins": upstream,
                    "estimated_recovery_window": "15-30 minutes after human-approved deployment",
                },
                "risk": {
                    "level": "MEDIUM",
                    "likelihood": "LOW",
                    "impact_severity": "MEDIUM",
                    "blast_radius": f"{len(affected)} component(s)",
                    "matrix": {"probability": "Low (0.15)", "severity": "Medium (2/4)", "score": "Moderate"},
                    "mitigations": [
                        "Support dual-field read (record.get(new_field) or record.get(old_field)) during transition.",
                        "Run dry-run validation against dead-letter batch before production merge.",
                    ],
                },
                "validation": {
                    "pre_change_checks": [
                        f"Inspect latest schema version payload in schema_registry for '{new_field}'.",
                        f"Run unit/contract tests against sample payload of '{component}'.",
                    ],
                    "post_change_checks": [
                        f"Monitor {component} batch completion rate and confirm zero KeyError exceptions.",
                        f"Verify downstream mart freshness SLA recovers on {', '.join(downstream) or component}.",
                    ],
                },
                "success_criteria": [
                    "0 KeyError exceptions across 3 consecutive scheduled runs.",
                    "Downstream dataset partition freshness restored within SLA.",
                ],
                "rollback": {
                    "strategy": "Revert consumer compatibility PR or pin upstream schema compatibility alias if dual-read misbehaves.",
                    "steps": [
                        "Engineer manually reverts PR in source control if validation fails.",
                        "Pause scheduled replay DAG until contract parity is verified.",
                    ],
                    "manual_owner": "On-call Data Platform Engineer (human execution required)",
                },
                "rollback_triggers": [
                    "Error rate remains > 1% on first post-fix batch.",
                    "Unexpected null rate > 0.5% on mapped customer tier column.",
                ],
                "supporting_evidence_ids": cited_ids,
                "execution_permitted": False,
            }
        ]

    # General domain-aware advisory plan for all other domains
    domain_plans = {
        "RATE_LIMITING": (
            f"Configure exponential backoff with jitter, bounded concurrency, and circuit-breaker throttling on callers of '{component}'.",
            "Request burst exceeded upstream rate quota causing HTTP 429 failures.",
            "Lower client QPS below quota ceiling and verify 429 rate drops to 0%.",
        ),
        "AUTH_CREDENTIALS": (
            f"Rotate and synchronize valid credentials/certificates in the secret store for '{component}' and verify service reload by human operator.",
            "Expired token/certificate or unsynced secret caused HTTP 401/TLS failures.",
            "Confirm 2xx auth handshake rate reaches 100% in staging and production.",
        ),
        "DATABASE_CONNECTIVITY": (
            f"Audit connection pool sizing, idle connection reaping, and database primary health/slot limits for '{component}'.",
            "Connection pool saturation or database slot/endpoint failure blocked queries.",
            "Confirm pool wait time < 20ms and zero connection refused errors.",
        ),
        "NETWORK_PARTITION": (
            f"Inspect security group/route table changes, DNS resolution, and cross-AZ link packet loss impacting '{component}'.",
            "Network timeouts/packet drops interrupted service-to-service communication.",
            "Confirm synthetic probe packet loss = 0% and p99 latency returns to baseline.",
        ),
        "MEMORY_EXHAUSTION": (
            f"Reduce in-memory batch chunk size / switch to streaming processing and review container memory limits for '{component}'.",
            "Unbounded memory growth triggered OOMKilled (Exit 137).",
            "Confirm peak container RSS remains below 70% of cgroup memory limit.",
        ),
        "DATA_QUALITY_NULLS": (
            f"Add upstream schema non-null validation gate and defensive null-handling / quarantine routing in '{component}'.",
            "Unexpected NULL values violated downstream non-null assumptions.",
            "Confirm null-quarantine counts and zero unhandled Null/NoneType exceptions.",
        ),
        "DATA_QUALITY_DUPLICATES": (
            f"Introduce deterministic deduplication / idempotent upsert keying in '{component}' before target write.",
            "Duplicate upstream emission caused unique constraint / integrity failures.",
            "Confirm zero primary key collisions across replay batch.",
        ),
        "UPSTREAM_DATA_MISSING": (
            f"Add upstream partition readiness sensor / SLA wait threshold before triggering '{component}'.",
            "Downstream pipeline executed before upstream partition was committed.",
            "Confirm downstream only triggers after upstream manifest _SUCCESS exists.",
        ),
        "TRANSFORMATION_LOGIC": (
            f"Revert or patch the faulty arithmetic/edge-case guard in '{component}' transformation code with unit regression tests.",
            "Recent transformation logic defect caused calculation/runtime failure.",
            "Confirm regression suite passes and output metric invariants hold.",
        ),
    }

    action_text, mechanism_text, success_text = domain_plans.get(
        domain,
        (
            f"Perform targeted read-only verification and controlled human-approved remediation for '{component}'.",
            diagnosis.get("root_cause_statement", "Validated incident root cause."),
            "Confirm error rate returns to 0% and service SLAs stabilize.",
        ),
    )

    return [
        {
            "id": f"REC-{inc_short}-01",
            "action": action_text,
            "rationale": f"{mechanism_text} Grounded in evidence: {', '.join(cited_ids)}.",
            "preconditions": [
                "Human engineering review of supporting evidence and blast radius.",
                "Verify target component config and staging parity prior to manual change.",
            ],
            "impact": {
                "summary": f"Addresses failure on {component}; downstream scope: {', '.join(downstream) or 'local component'}.",
                "affected_components": affected,
                "upstream_origins": upstream,
                "estimated_recovery_window": "15-45 minutes under human supervision",
            },
            "risk": {
                "level": "MEDIUM",
                "likelihood": "LOW",
                "impact_severity": "MEDIUM",
                "blast_radius": f"{len(affected)} component(s)",
                "matrix": {"probability": "Low (0.20)", "severity": "Medium (2/4)", "score": "Moderate"},
                "mitigations": ["Validate in canary/staging first", "Monitor error budget continuously"],
            },
            "validation": {
                "pre_change_checks": ["Review cited evidence hashes and timeline causality."],
                "post_change_checks": [f"Verify health telemetry and zero recurrence on {component}."],
            },
            "success_criteria": [success_text, "Zero recurrence across 30-minute observation window."],
            "rollback": {
                "strategy": "Human-executed rollback to previous verified configuration/build artifact.",
                "steps": ["Restore prior version/config in change-management pipeline.", "Re-verify telemetry baseline."],
                "manual_owner": "On-call SRE / Service Owner",
            },
            "rollback_triggers": ["Error rate exceeds baseline by > 2% within 10 minutes of change."],
            "supporting_evidence_ids": cited_ids,
            "execution_permitted": False,
        }
    ]


def run_remediation_advisor(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    diagnosis = state.get("diagnosis", {})
    sig = state.get("normalized_signal", {})
    inc_short = state.get("incident_id", "INC").replace("INC-", "")[:6]

    # Safety gate: never produce recommendations if diagnosis is not validated
    if not diagnosis.get("is_validated") or diagnosis.get("status") != "CONFIRMED":
        duration_ms = max(1, int((time.perf_counter() - start) * 1000))
        runs = list(state.get("agent_runs", []))
        runs.append(
            {
                "agent_name": "remediation_advisor",
                "agent_order": 9,
                "attempt": 1,
                "status": "SKIPPED",
                "duration_ms": duration_ms,
                "input_summary": "Diagnosis not validated",
                "output_summary": "Skipped recommendation generation for unvalidated/inconclusive diagnosis",
            }
        )
        return {"recommendations": [], "execution_permitted": False, "agent_runs": runs}

    recs = _build_advisory_for_domain(
        domain=state.get("failure_domain", "UNKNOWN"),
        component=sig.get("component", "unknown-component"),
        diagnosis=diagnosis,
        evidence_items=state.get("evidence_items", []),
        graph_metrics=state.get("graph_metrics", {}),
        cited_ids=list(diagnosis.get("cited_evidence_ids", [])),
        inc_short=inc_short,
    )

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "remediation_advisor",
            "agent_order": 9,
            "attempt": 1,
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Validated diagnosis (confidence={diagnosis.get('confidence_score')})",
            "output_summary": f"Produced {len(recs)} non-executing advisory recommendation(s); execution_permitted=False",
        }
    )

    return {
        "recommendations": recs,
        "execution_permitted": False,
        "agent_runs": runs,
    }
