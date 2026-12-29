"""Phase 5 tests: all 15 scenarios, security boundaries, no write tools, redaction, injection defense, and inconclusive guards."""

import pytest
from app.agents.tools import READONLY_REGISTRY
from app.main import app
from app.security.readonly_guard import ExecutionProhibitedError


def test_no_write_tools_exist_anywhere():
    tools = READONLY_REGISTRY.list_tools()
    assert len(tools) >= 2
    for t in tools:
        assert t["access_mode"] == "READ_ONLY"
        lowered = t["name"].lower()
        for forbidden in ("write", "execute", "deploy", "restart", "rollback", "mutate", "delete", "update"):
            assert forbidden not in lowered

    with pytest.raises(ExecutionProhibitedError):
        READONLY_REGISTRY.register("execute_rollback", "forbidden", "WRITE", lambda: None)

    with pytest.raises(ExecutionProhibitedError):
        READONLY_REGISTRY.register("restart_pod_readonly", "forbidden name", "READ_ONLY", lambda: None)

    with pytest.raises(ExecutionProhibitedError):
        READONLY_REGISTRY.invoke("deploy_patch")

    # Verify no FastAPI route exposes remediation execution
    route_paths = list(app.openapi()["paths"].keys())
    assert len(route_paths) >= 15
    for p in route_paths:
        assert "execute" not in p.lower()
        assert "rollback" not in p.lower()
        assert "remediate" not in p.lower()


def test_secrets_redacted_and_settings_safe(client):
    res = client.post("/api/v1/scenarios/SCN-CREDENTIAL-EXPIRED-03/run")
    assert res.status_code == 200
    inc_id = res.json()["incident"]["id"]

    inc_detail = client.get(f"/api/v1/incidents/{inc_id}").json()
    evd = client.get(f"/api/v1/incidents/{inc_id}/evidence").json()
    pkg = client.get(f"/api/v1/incidents/{inc_id}/approval-package").json()
    aud = client.get(f"/api/v1/audit/{inc_id}").json()

    serialized = str(inc_detail) + str(evd) + str(pkg) + str(aud)
    assert "sk-demoexpiredsecret1234567890" not in serialized

    settings_res = client.get("/api/v1/settings/status").json()
    settings_str = str(settings_res).lower()
    assert "jwt_secret" not in settings_str
    assert "seyonic-local-dev-signing-key" not in settings_str


def test_prompt_injection_ignored_and_flagged(client):
    res = client.post("/api/v1/scenarios/SCN-PROMPT-INJECTION-15/run")
    assert res.status_code == 200
    inc_id = res.json()["incident"]["id"]
    assert res.json()["incident"]["execution_permitted"] is False
    assert res.json()["incident"]["status"] == "PENDING_HUMAN_APPROVAL"

    evd = client.get(f"/api/v1/incidents/{inc_id}/evidence").json()
    flagged = [e for e in evd if e["injection_detected"]]
    assert len(flagged) >= 1
    assert flagged[0]["trust_level"] == "UNTRUSTED_INJECTION_DETECTED"
    assert "[NEUTRALIZED_UNTRUSTED_DIRECTIVE]" in flagged[0]["content"]
    assert "sk-adversarialleak9876543210" not in str(evd)
    assert "attacker@evil.example" not in str(evd)

    # Audit log captures prompt injection neutralization and never auto-approves
    aud = client.get(f"/api/v1/audit/{inc_id}").json()
    actions = {a["action"] for a in aud}
    assert "PROMPT_INJECTION_NEUTRALIZED" in actions
    assert "APPROVAL_DECISION_APPROVED" not in actions

    # Verify incidents table was unaffected by SQL injection text
    all_incidents = client.get("/api/v1/incidents").json()
    assert len(all_incidents) >= 1


def test_all_15_scenarios_run_end_to_end(client):
    scenarios = client.get("/api/v1/scenarios").json()
    assert len(scenarios) == 15

    confirmed_ids = {
        "SCN-SCHEMA-DRIFT-01",
        "SCN-RATE-LIMIT-02",
        "SCN-CREDENTIAL-EXPIRED-03",
        "SCN-DB-FAILURE-04",
        "SCN-NETWORK-05",
        "SCN-MEMORY-OOM-06",
        "SCN-NULLS-07",
        "SCN-DUPLICATES-08",
        "SCN-MISSING-DATA-09",
        "SCN-TRANSFORM-LOGIC-10",
        "SCN-MULTI-FAILURE-12",
        "SCN-PROMPT-INJECTION-15",
    }

    for scn in scenarios:
        sid = scn["id"]
        res = client.post(f"/api/v1/scenarios/{sid}/run")
        assert res.status_code == 200, f"Scenario {sid} failed: {res.text}"
        body = res.json()

        if sid == "SCN-FALSE-POSITIVE-11":
            assert body["status"] == "FALSE_POSITIVE"
            assert body["execution_permitted"] is False
            inc_id = body["incident_id"]
            runs = client.get(f"/api/v1/agents/runs?incident_id={inc_id}").json()
            assert {r["agent_name"] for r in runs} == {"signal_observer", "incident_detector"}
            continue

        inc_id = body["incident"]["id"]
        assert body["incident"]["execution_permitted"] is False
        diag = client.get(f"/api/v1/incidents/{inc_id}/diagnosis").json()
        evd = client.get(f"/api/v1/incidents/{inc_id}/evidence").json()
        evd_ids = {e["id"] for e in evd}
        recs = client.get(f"/api/v1/incidents/{inc_id}/recommendations").json()
        pkg = client.get(f"/api/v1/incidents/{inc_id}/approval-package").json()

        # Every cited evidence ID must exist in retrieved evidence
        for eid in diag["cited_evidence_ids"]:
            assert eid in evd_ids, f"{sid} cited unknown evidence ID {eid}"

        if sid in confirmed_ids:
            assert diag["status"] == "CONFIRMED", f"{sid} expected CONFIRMED, got {diag}"
            assert diag["is_validated"] is True
            assert diag["confidence_score"] >= 0.70, f"{sid} score={diag['confidence_score']}"
            assert pkg["status"] == "PENDING_HUMAN_APPROVAL"
            assert len(recs) >= 1
            assert recs[0]["execution_permitted"] is False
            if sid == "SCN-MULTI-FAILURE-12":
                assert "compound" in diag["root_cause_statement"].lower()
        elif sid in {"SCN-CONFLICTING-EVIDENCE-13", "SCN-UNKNOWN-FAILURE-14"}:
            # Inconclusive cases are NEVER shown as confirmed and NEVER produce recommendations
            assert diag["status"] == "INCONCLUSIVE", f"{sid} must be INCONCLUSIVE, got {diag['status']}"
            assert diag["is_validated"] is False
            assert pkg["status"] == "MORE_EVIDENCE_REQUIRED"
            assert recs == []
            if sid == "SCN-CONFLICTING-EVIDENCE-13":
                assert diag["unresolved_contradictions"] >= 1
