# Seyonic AI — Hackathon Demo Script

**Duration:** 5 Minutes  
**Tagline:** *“From Signal to Root Cause. From Diagnosis to Approved Action.”*

---

## Pre-Demo Verification
1. Start backend (`uvicorn app.main:app --host 127.0.0.1 --port 8000`) and frontend (`npm run dev` on port `5173`).
2. Confirm `/api/v1/health` returns `status: healthy` and `execution_permitted: false`.
3. Open `http://localhost:5173` in Chrome.

---

## Act 1: Command Center & Primary Schema Drift Demo (0:00 – 1:45)
1. Point out the persistent **SYNTHETIC DEMO DATA** indicator in the header and `execution_permitted: false` lock in the sidebar.
2. Click **Run Primary Demo** (`SCN-SCHEMA-DRIFT-01`) on the **Command Center**.
3. Open **Investigation Workspace**: show the 10-agent LangGraph DAG where Agent 8 looped back to Agent 4 on Pass 2 to inspect upstream schema registry diffs and git diffs before validating.
4. Open **Failure Propagation Map**: highlight `billing_ledger_sync` (`HEALTHY`, green), `crm_ingest_api` (`CONFIRMED`, red), and `revenue_attribution_etl` / `executive_kpi_mart` (`IMPACTED`, yellow).

## Act 2: Evidence Grounding & Confidence Transparency (1:45 – 3:00)
1. Open **Incident Time Machine**: click the **Earliest Abnormality** marker (`crm_ingest_api` commit / schema registry publish at `14:03Z–14:05Z`, preceding the `14:22Z` ETL failure) and open the **Evidence Drawer** showing its SHA-256 content hash and `READ_ONLY` method.
2. Open **Evidence DNA Graph** & **Hypothesis Tournament**: show how `Upstream Schema Breaking Change / Field Rename` is `SUPPORTED` while `Downstream Transformation Code Regression` and `Infrastructure Fault` are `CONTRADICTED`.
3. Open **Root Cause Analysis**: point to the confidence breakdown (`0.35 coverage + 0.25 diversity + 0.25 timeline + 0.15 completeness`) and the explicit disclaimer that the score is not proof.

## Act 3: Advisory Remediation & Mandatory Human Governance (3:00 – 4:15)
1. Open **Remediation Advisor**: inspect the dual-field compatibility recommendation, risk matrix, pre/post validation checks, and manual rollback steps. Emphasize zero automated execution.
2. Open **Approval Center**:
   - Point out the mandatory banner: *“Approval records an engineering decision only. Seyonic AI does not execute remediation.”*
   - Sign in as `reviewer` (`ReviewerPass!2026`), add an engineering comment, and click **Approve Advisory**.
   - Export **JSON**, **Markdown**, and **PDF** directly from the Approval Center.

## Act 4: Safety Boundaries — Inconclusive & Adversarial Logs (4:15 – 5:00)
1. Open **Incident Intake** and run `SCN-CONFLICTING-EVIDENCE-13` (conflicting evidence): demonstrate that contradictions keep the diagnosis `INCONCLUSIVE`, skip Agent 9, and generate a `MORE_EVIDENCE_REQUIRED` package with zero recommendations.
2. Run `SCN-PROMPT-INJECTION-15` (prompt injection + leaked token in logs): open **Audit Center** and **Evidence Drawer** to show the API token redacted (`Bearer [REDACTED:TOKEN]`), injection neutralized (`[NEUTRALIZED_UNTRUSTED_DIRECTIVE]`), and `PROMPT_INJECTION_NEUTRALIZED` logged with `execution_permitted` still `false`.
