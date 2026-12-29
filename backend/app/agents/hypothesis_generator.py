"""Agent 3: Hypothesis Generator — produces competing hypotheses with support & refute criteria."""

import time
from typing import Any
from app.agents.state import InvestigationState


DOMAIN_HYPOTHESIS_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "SCHEMA_CONTRACT": [
        {
            "title": "Upstream Schema Breaking Change / Field Rename",
            "category": "SCHEMA_DRIFT",
            "description": "An upstream producer renamed or removed a required field while downstream consumers still read the legacy field name.",
            "supporting_criteria": ["Schema diff or git diff shows field rename/removal", "Logs show KeyError or missing field alongside new field name"],
            "refuting_criteria": ["Schema registry shows no recent version bump or field diff", "Upstream payload still contains the expected field"],
        },
        {
            "title": "Downstream Transformation Code Regression",
            "category": "CODE_BUG",
            "description": "A recent change in the downstream transformer introduced an incorrect column lookup or typo.",
            "supporting_criteria": ["Recent commit in downstream transformer changed column name", "Upstream schema remained unchanged"],
            "refuting_criteria": ["Downstream code has not changed recently while upstream schema changed"],
        },
        {
            "title": "Upstream Secondary Feed Corruption or Infrastructure Fault",
            "category": "INFRA_OR_SECONDARY",
            "description": "An auxiliary dependency or worker OOM/network fault truncated records before parsing.",
            "supporting_criteria": ["OOMKilled, network timeouts, or secondary upstream errors present"],
            "refuting_criteria": ["Resource telemetry and secondary feeds report healthy baseline"],
        },
    ],
    "RATE_LIMITING": [
        {
            "title": "Upstream API Quota Exhaustion / Retry Storm",
            "category": "RATE_LIMIT",
            "description": "Client burst or unthrottled retries exceeded upstream API rate quota, triggering HTTP 429 responses.",
            "supporting_criteria": ["HTTP 429 / Retry-After headers in logs", "Request rate spike above quota"],
            "refuting_criteria": ["Request volume remained below configured rate ceiling"],
        },
        {
            "title": "Upstream Gateway Misconfiguration",
            "category": "CONFIG_CHANGE",
            "description": "API gateway rate limit threshold was lowered by a config change.",
            "supporting_criteria": ["Config diff shows lowered quota threshold"],
            "refuting_criteria": ["Quota configuration unchanged while caller concurrency spiked"],
        },
    ],
    "AUTH_CREDENTIALS": [
        {
            "title": "Expired Token, Certificate, or Unsynced Secret Rotation",
            "category": "CREDENTIAL_EXPIRY",
            "description": "Authentication failed due to an expired API token/TLS certificate or unsynchronized secret rotation.",
            "supporting_criteria": ["HTTP 401/403 or TLS expired error with timestamp past expiry"],
            "refuting_criteria": ["Credentials valid and not expired; error originates from network/DNS"],
        },
        {
            "title": "IAM Policy / Scope Regression",
            "category": "PERMISSION_CHANGE",
            "description": "Service principal permissions were narrowed recently.",
            "supporting_criteria": ["IAM policy diff revoked required scope"],
            "refuting_criteria": ["Policy scopes intact; expiry timestamp passed"],
        },
    ],
    "DATABASE_CONNECTIVITY": [
        {
            "title": "Database Connection Pool Saturation or Endpoint Unavailability",
            "category": "DB_CONNECTION",
            "description": "Connection pool exhausted or database primary became unreachable / refused connections.",
            "supporting_criteria": ["Connection refused / timeout / max_connections exhausted in DB telemetry"],
            "refuting_criteria": ["Database connections healthy and latency nominal"],
        },
        {
            "title": "Long-Running Query Lock Contention",
            "category": "DB_LOCK",
            "description": "Unindexed query or DDL lock blocked connection checkout.",
            "supporting_criteria": ["Lock wait metrics or active blocked PIDs in DB stats"],
            "refuting_criteria": ["No active locks; connection refused at TCP layer"],
        },
    ],
    "NETWORK_PARTITION": [
        {
            "title": "Inter-Service Network Partition / DNS Failure / Packet Loss",
            "category": "NETWORK",
            "description": "Packet loss, security group rule change, or DNS failure prevented service-to-service communication.",
            "supporting_criteria": ["ETIMEDOUT / packet loss / NXDOMAIN / route table change"],
            "refuting_criteria": ["Network RTT and packet delivery 100% nominal"],
        },
        {
            "title": "Target Service Crash",
            "category": "COMPUTE",
            "description": "Target host process terminated rather than network dropping packets.",
            "supporting_criteria": ["Target pod restart or OOMKilled"],
            "refuting_criteria": ["Target service healthy internally while ingress unreachable"],
        },
    ],
    "MEMORY_EXHAUSTION": [
        {
            "title": "Container Memory Leak / Unbounded Batch OOMKilled",
            "category": "OOM",
            "description": "In-memory batch size or leak exceeded container cgroup limit, causing kernel OOM kill (Exit 137).",
            "supporting_criteria": ["OOMKilled / Exit 137 / RSS reaching memory limit"],
            "refuting_criteria": ["Container memory utilization stayed low (<50%)"],
        },
        {
            "title": "Upstream Payload Spike",
            "category": "DATA_VOLUME",
            "description": "Sudden input volume surge exceeded static worker memory allocation.",
            "supporting_criteria": ["Input batch size 5x-10x normal"],
            "refuting_criteria": ["Input size normal while memory grew monotonically"],
        },
    ],
    "DATA_QUALITY_NULLS": [
        {
            "title": "Unexpected NULL Values Breaking Downstream NOT NULL / Dereference",
            "category": "NULL_DATA",
            "description": "Upstream emitted unexpected null values in a field assumed non-null by downstream logic.",
            "supporting_criteria": ["Null count spike or NOT NULL violation / NoneType error"],
            "refuting_criteria": ["All records non-null in upstream sample"],
        },
        {
            "title": "Schema Column Rename",
            "category": "SCHEMA_DRIFT",
            "description": "Field was renamed rather than populated with NULL.",
            "supporting_criteria": ["KeyError or schema rename diff"],
            "refuting_criteria": ["Key exists in payload with null value"],
        },
    ],
    "DATA_QUALITY_DUPLICATES": [
        {
            "title": "Upstream Duplicate Emission / Missing Idempotency Deduplication",
            "category": "DUPLICATES",
            "description": "Producer retries emitted duplicate primary keys without downstream deduplication.",
            "supporting_criteria": ["UniqueViolation / duplicate key counts > 0"],
            "refuting_criteria": ["Zero duplicate keys found in input batch"],
        },
        {
            "title": "Downstream Double-Execution",
            "category": "SCHEDULER",
            "description": "Two concurrent workers processed the same partition.",
            "supporting_criteria": ["Overlapping job run IDs on identical partition"],
            "refuting_criteria": ["Single worker execution; duplicates exist inside source partition"],
        },
    ],
    "UPSTREAM_DATA_MISSING": [
        {
            "title": "Missing Upstream Partition / Upstream Job Delayed or Empty",
            "category": "MISSING_DATA",
            "description": "Expected upstream dataset partition did not arrive before downstream SLA window.",
            "supporting_criteria": ["NoSuchKey / 0 rows / upstream job delayed or skipped"],
            "refuting_criteria": ["Upstream partition present with expected row count"],
        },
        {
            "title": "Downstream Path Configuration Bug",
            "category": "CONFIG_BUG",
            "description": "Downstream looked in wrong date prefix.",
            "supporting_criteria": ["Config change altered partition path template"],
            "refuting_criteria": ["Path template unchanged; upstream actually failed to write"],
        },
    ],
    "TRANSFORMATION_LOGIC": [
        {
            "title": "Faulty Transformation Logic / Unhandled Edge Case in Deploy",
            "category": "TRANSFORM_BUG",
            "description": "Recent code deploy introduced flawed arithmetic, division by zero, or incorrect business formula.",
            "supporting_criteria": ["Git diff in transform logic + runtime arithmetic/assertion failure"],
            "refuting_criteria": ["Transform code unchanged and input schema drifted"],
        },
        {
            "title": "Corrupted Input Data",
            "category": "DATA_QUALITY",
            "description": "Input values outside valid domain caused calculation failure.",
            "supporting_criteria": ["Input anomalies without code change"],
            "refuting_criteria": ["Input values valid; code change introduced regression"],
        },
    ],
}


def run_hypothesis_generator(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    domain = state.get("failure_domain", "UNKNOWN")
    sig = state.get("normalized_signal", {})
    inc_short = state.get("incident_id", "INC").replace("INC-", "")[:6]

    templates = list(
        DOMAIN_HYPOTHESIS_TEMPLATES.get(
            domain,
            [
                {
                    "title": "Unclassified Upstream Dependency or Telemetry Gap",
                    "category": "UNKNOWN_ORIGIN",
                    "description": "Failure lacks clear domain signature; could originate from upstream dependency, transient fault, or uninstrumented service.",
                    "supporting_criteria": ["Direct error log or metric anomaly pointing to specific origin"],
                    "refuting_criteria": ["Conflicting or absent evidence across telemetry sources"],
                },
                {
                    "title": "Downstream Runtime or Configuration Anomaly",
                    "category": "LOCAL_ANOMALY",
                    "description": "Local runtime error on the alerting component without external upstream trigger.",
                    "supporting_criteria": ["Local stack trace, config diff, or resource exhaustion"],
                    "refuting_criteria": ["Local resources and config unchanged"],
                },
            ],
        )
    )

    # Also generate secondary candidate hypothesis if normalized signal indicates compound symptoms
    summary_low = str(sig.get("summary", "")).lower()
    existing_cats = {t["category"] for t in templates}
    if ("429" in summary_low or "rate limit" in summary_low) and "RATE_LIMIT" not in existing_cats:
        templates.append(DOMAIN_HYPOTHESIS_TEMPLATES["RATE_LIMITING"][0])
    if ("connection refused" in summary_low or "pool exhausted" in summary_low) and "DB_CONNECTION" not in existing_cats:
        templates.append(DOMAIN_HYPOTHESIS_TEMPLATES["DATABASE_CONNECTIVITY"][0])
    if ("oom" in summary_low or "137" in summary_low) and "OOM" not in existing_cats:
        templates.append(DOMAIN_HYPOTHESIS_TEMPLATES["MEMORY_EXHAUSTION"][0])

    hypotheses: list[dict[str, Any]] = []
    for idx, tpl in enumerate(templates, start=1):
        hypotheses.append(
            {
                "id": f"HYP-{inc_short}-{idx:02d}",
                "title": tpl["title"],
                "category": tpl["category"],
                "description": tpl["description"],
                "supporting_criteria": tpl["supporting_criteria"],
                "refuting_criteria": tpl["refuting_criteria"],
                "supporting_evidence_ids": [],
                "refuting_evidence_ids": [],
                "status": "INSUFFICIENT_EVIDENCE",
                "score": 0.0,
                "rationale": f"Generated for {sig.get('component')} under domain {domain}.",
            }
        )

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "hypothesis_generator",
            "agent_order": 3,
            "attempt": 1,
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Domain={domain}, Component={sig.get('component')}",
            "output_summary": f"Generated {len(hypotheses)} competing hypotheses",
        }
    )

    return {"hypotheses": hypotheses, "agent_runs": runs}
