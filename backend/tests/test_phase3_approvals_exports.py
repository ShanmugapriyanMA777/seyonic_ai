"""Phase 3 tests: Agents 9-10, approval package states, reviewer RBAC, no execution, and JSON/MD/PDF/CSV exports."""


def _login(client, username: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_validated_package_exports_and_reviewer_rbac(client):
    run_res = client.post("/api/v1/scenarios/SCN-SCHEMA-DRIFT-01/run")
    assert run_res.status_code == 200
    inc_id = run_res.json()["incident"]["id"]
    assert run_res.json()["incident"]["status"] == "PENDING_HUMAN_APPROVAL"

    recs = client.get(f"/api/v1/incidents/{inc_id}/recommendations").json()
    assert len(recs) >= 1
    assert recs[0]["execution_permitted"] is False
    assert len(recs[0]["supporting_evidence_ids"]) >= 1
    assert recs[0]["risk"]["level"] == "MEDIUM"
    assert "steps" in recs[0]["rollback"]

    pkg = client.get(f"/api/v1/incidents/{inc_id}/approval-package").json()
    assert pkg["status"] == "PENDING_HUMAN_APPROVAL"
    assert pkg["execution_permitted"] is False
    assert "Approval records an engineering decision only" in pkg["disclaimer"]

    pkg_id = pkg["id"]

    # JSON, Markdown, and PDF exports work
    json_exp = client.get(f"/api/v1/approval-packages/{pkg_id}/export?format=json")
    assert json_exp.status_code == 200
    assert json_exp.json()["execution_permitted"] is False

    md_exp = client.get(f"/api/v1/approval-packages/{pkg_id}/export?format=markdown")
    assert md_exp.status_code == 200
    assert "Approval records an engineering decision only" in md_exp.text

    pdf_exp = client.get(f"/api/v1/approval-packages/{pkg_id}/export?format=pdf")
    assert pdf_exp.status_code == 200
    assert pdf_exp.content.startswith(b"%PDF")

    # Unauthenticated approval decision rejected (401)
    unauth = client.post(
        f"/api/v1/approval-packages/{pkg_id}/decision",
        json={"decision": "APPROVED", "comment": "Looks good"},
    )
    assert unauth.status_code == 401

    # Non-reviewer role rejected (403)
    analyst_token = _login(client, "analyst", "AnalystPass!2026")
    forbidden = client.post(
        f"/api/v1/approval-packages/{pkg_id}/decision",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"decision": "APPROVED", "comment": "Analyst attempt"},
    )
    assert forbidden.status_code == 403

    # Reviewer trying execution_permitted=True rejected (422)
    reviewer_token = _login(client, "reviewer", "ReviewerPass!2026")
    exec_attempt = client.post(
        f"/api/v1/approval-packages/{pkg_id}/decision",
        headers={"Authorization": f"Bearer {reviewer_token}"},
        json={"decision": "APPROVED", "comment": "Try exec", "execution_permitted": True},
    )
    assert exec_attempt.status_code == 422

    # Valid reviewer decision records APPROVED with execution_permitted=False
    approved = client.post(
        f"/api/v1/approval-packages/{pkg_id}/decision",
        headers={"Authorization": f"Bearer {reviewer_token}"},
        json={"decision": "APPROVED", "comment": "Reviewed schema diff and rollback plan."},
    )
    assert approved.status_code == 200
    approved_pkg = approved.json()
    assert approved_pkg["status"] == "APPROVED"
    assert approved_pkg["execution_permitted"] is False
    assert len(approved_pkg["decisions"]) == 1
    assert approved_pkg["decisions"][0]["reviewer_username"] == "reviewer"

    # Audit CSV export works
    csv_res = client.get("/api/v1/audit/export?format=csv")
    assert csv_res.status_code == 200
    assert "APPROVAL_DECISION_APPROVED" in csv_res.text


def test_inconclusive_skips_agent_9_and_sets_more_evidence_required(client):
    res = client.post(
        "/api/v1/incidents",
        json={
            "title": "Unknown telemetry gap on edge_gateway",
            "description": "Intermittent unattributed error without supporting logs.",
            "severity": "MEDIUM",
            "component": "edge_gateway",
            "telemetry_override": {"pass_1_records": [], "pass_2_records": [], "pass_3_records": []},
            "auto_investigate": True,
        },
    )
    assert res.status_code == 201
    inc_id = res.json()["id"]

    recs = client.get(f"/api/v1/incidents/{inc_id}/recommendations").json()
    assert recs == []

    pkg = client.get(f"/api/v1/incidents/{inc_id}/approval-package").json()
    assert pkg["status"] == "MORE_EVIDENCE_REQUIRED"
    assert pkg["execution_permitted"] is False
    assert pkg["package_json"]["recommendations"] == []

    runs = client.get(f"/api/v1/agents/runs?incident_id={inc_id}").json()
    agent9_runs = [r for r in runs if r["agent_name"] == "remediation_advisor"]
    assert len(agent9_runs) == 1
    assert agent9_runs[0]["status"] == "SKIPPED"
