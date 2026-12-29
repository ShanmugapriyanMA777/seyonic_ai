"""Phase 2 tests: Agents 1-8 LangGraph pipeline, schema drift demo, false positive short-circuit, retry limit, and evidence ID validation."""

from app.agents.evidence_validator import validate_diagnosis_evidence_ids


def test_primary_schema_drift_demo_agents_1_to_8(client):
    res = client.post("/api/v1/scenarios/SCN-SCHEMA-DRIFT-01/run")
    assert res.status_code == 200
    body = res.json()
    inc_id = body["incident"]["id"]
    assert body["incident"]["execution_permitted"] is False
    assert body["incident"]["failure_domain"] == "SCHEMA_CONTRACT"

    diag_res = client.get(f"/api/v1/incidents/{inc_id}/diagnosis")
    assert diag_res.status_code == 200
    diag = diag_res.json()
    assert diag["status"] == "CONFIRMED"
    assert diag["is_validated"] is True
    assert diag["confidence_score"] >= 0.70
    assert "customer_segment" in diag["root_cause_statement"]
    assert "customer_tier" in diag["root_cause_statement"]
    assert len(diag["causal_chain"]) >= 2

    evd_res = client.get(f"/api/v1/incidents/{inc_id}/evidence")
    assert evd_res.status_code == 200
    evidence = evd_res.json()
    evidence_ids = {e["id"] for e in evidence}
    assert len(evidence) >= 5
    for e in evidence:
        assert len(e["content_hash"]) == 64
        assert e["is_synthetic"] is True

    # Every causal chain claim links to retrieved evidence IDs
    for step in diag["causal_chain"]:
        assert len(step["evidence_ids"]) >= 1
        for eid in step["evidence_ids"]:
            assert eid in evidence_ids

    # Timeline & NetworkX dependencies populated
    tml_res = client.get(f"/api/v1/incidents/{inc_id}/timeline")
    assert tml_res.status_code == 200
    tml = tml_res.json()
    assert any(t["is_earliest_abnormality"] for t in tml)

    dep_res = client.get(f"/api/v1/incidents/{inc_id}/dependencies")
    assert dep_res.status_code == 200
    deps = dep_res.json()
    assert len(deps) >= 4
    status_by_node = {}
    for d in deps:
        status_by_node[d["source_node"]] = d["source_status"]
        status_by_node[d["target_node"]] = d["target_status"]
    assert status_by_node.get("billing_ledger_sync") == "HEALTHY"
    assert status_by_node.get("crm_ingest_api") in {"CONFIRMED", "SUSPECTED_ORIGIN"}


def test_false_positive_ends_after_agent_2(client):
    res = client.post(
        "/api/v1/incidents",
        json={
            "title": "Transient health probe blip",
            "description": "Synthetic probe recovered within 2 seconds, 0 errors, no customer impact, false alarm",
            "severity": "LOW",
            "component": "checkout_api",
            "telemetry_override": {},
            "auto_investigate": True,
        },
    )
    assert res.status_code == 201
    inc = res.json()
    assert inc["status"] == "FALSE_POSITIVE"

    runs_res = client.get(f"/api/v1/agents/runs?incident_id={inc['id']}")
    assert runs_res.status_code == 200
    agent_names = {r["agent_name"] for r in runs_res.json()}
    assert agent_names == {"signal_observer", "incident_detector"}


def test_weak_evidence_retries_at_most_twice_then_inconclusive(client):
    res = client.post(
        "/api/v1/incidents",
        json={
            "title": "Intermittent unattributed error on edge_router",
            "description": "Intermittent unattributed anomaly reported without stack trace or log details.",
            "severity": "MEDIUM",
            "component": "edge_router",
            "telemetry_override": {
                "pass_1_records": [],
                "pass_2_records": [],
                "pass_3_records": [],
            },
            "auto_investigate": True,
        },
    )
    assert res.status_code == 201
    inc = res.json()
    assert inc["status"] == "INCONCLUSIVE"

    runs_res = client.get(f"/api/v1/agents/runs?incident_id={inc['id']}")
    runs = runs_res.json()
    evd_runs = [r for r in runs if r["agent_name"] == "evidence_investigator"]
    assert len(evd_runs) == 3  # Initial pass + max 2 retries


def test_invalid_evidence_ids_rejected():
    ok, invalid, issues = validate_diagnosis_evidence_ids(
        {
            "cited_evidence_ids": ["EVD-REAL-01", "EVD-FABRICATED-999"],
            "causal_chain": [{"step": 1, "evidence_ids": ["EVD-FABRICATED-999"]}],
        },
        {"EVD-REAL-01"},
    )
    assert ok is False
    assert "EVD-FABRICATED-999" in invalid
    assert len(issues) >= 1
