"""Phase 1 tests: schema tables, health, auth, signal redaction, stats, and audit."""

from sqlalchemy import inspect
from app.database import build_engine


def test_all_15_tables_exist(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["safety_invariants"]["execution_permitted"] is False

    import os
    engine = build_engine(os.environ["DATABASE_URL"])
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    expected = {
        "users",
        "incidents",
        "signals",
        "evidence",
        "hypotheses",
        "timeline",
        "dependencies",
        "diagnoses",
        "recommendations",
        "approval_packages",
        "approval_decisions",
        "agent_runs",
        "tool_calls",
        "audit_logs",
        "scenarios",
    }
    assert expected.issubset(tables)


def test_auth_and_signal_intake_redaction(client):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"username": "reviewer", "password": "ReviewerPass!2026"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert login_res.json()["user"]["role"] == "reviewer"

    sig_res = client.post(
        "/api/v1/signals",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "source": "airflow",
            "component": "etl_worker",
            "severity_hint": "HIGH",
            "summary": "Connection error using Bearer sk-testsecretkey1234567890 for alice@example.com",
            "raw_payload": {"db_url": "postgresql://admin:SuperSecret99@db.internal:5432/prod"},
        },
    )
    assert sig_res.status_code == 201
    sig = sig_res.json()
    assert "sk-testsecretkey" not in sig["summary"]
    assert "alice@example.com" not in sig["summary"]
    assert "SuperSecret99" not in str(sig["raw_payload"])

    stats_res = client.get("/api/v1/stats")
    assert stats_res.status_code == 200
    assert stats_res.json()["summary"]["total_incidents"] == 1
    assert stats_res.json()["summary"]["execution_permitted"] is False

    audit_res = client.get("/api/v1/audit")
    assert audit_res.status_code == 200
    assert len(audit_res.json()) >= 2
