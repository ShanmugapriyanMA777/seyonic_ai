# Seyonic AI

**Autonomous Incident Intelligence & Remediation Advisory System**  
*“From Signal to Root Cause. From Diagnosis to Approved Action.”*

> **Safety Boundary:** Seyonic AI investigates incidents and produces evidence-grounded advisory recommendations only. No remediation executor, write connector, SQL mutation tool, deployment trigger, service restart, or automatic rollback exists anywhere in the codebase. `execution_permitted` is permanently `false`.

---

## Key Capabilities

- **10-Agent LangGraph Workflow (`backend/app/agents/`):**
  1. **Signal Observer** — Normalises signal source, timestamp, component, and redacted diagnostic cues.
  2. **Incident Detector** — Classifies genuine vs. false positive, severity, and failure domain using `scikit-learn` (`TfidfVectorizer` + `MultinomialNB` + cosine calibration). False positives end here as `FALSE_POSITIVE`.
  3. **Hypothesis Generator** — Builds competing root-cause candidates with explicit supporting and refuting criteria.
  4. **Evidence Investigator** — Strictly `READ_ONLY` evidence retrieval with SHA-256 hashes, timestamps, retrieval methods, and trust levels.
  5. **Timeline Reconstructor** — Chronological event reconstruction and earliest abnormality flagging.
  6. **Dependency Analyst** — `NetworkX` directed topology analysis classifying `HEALTHY`, `SUSPECTED_ORIGIN`, `CONFIRMED`, `IMPACTED`, and `UNKNOWN` nodes.
  7. **Root Cause Intelligence** — Causal chain construction, rejected hypotheses, missing evidence gaps, and configurable quantitative confidence scoring.
  8. **Evidence Validator** — Verifies every cited evidence ID against retrieved evidence, checks contradictions, retries Agent 4 at most twice, or marks `INCONCLUSIVE` (`MORE_EVIDENCE_REQUIRED`).
  9. **Remediation Advisor** — Advisory action, rationale, preconditions, impact, risk matrix, validation checks, success criteria, and manual rollback plan (skipped whenever diagnosis is inconclusive).
  10. **Approval Package Generator** — Produces exportable JSON, Markdown, and ReportLab PDF review packages.

- **Configurable Quantitative Confidence Score:**
  $$\text{Score} = \text{clamp}_{[0,1]}\big(0.35 \cdot \text{coverage} + 0.25 \cdot \text{diversity} + 0.25 \cdot \text{timeline} + 0.15 \cdot \text{completeness} - 0.20 \cdot \text{contradictions}\big)$$
  Scores below `0.70` or lacking direct evidence are classified `INCONCLUSIVE`. The score is an engineering review heuristic and never proof of root cause.

- **13-View Enterprise Console (`frontend/src/pages/`):**
  Command Center, Incident Intake, Investigation Workspace (React Flow), Incident Time Machine, Evidence DNA Graph, Hypothesis Tournament, Failure Propagation Map, Root Cause Analysis, Remediation Advisor, Approval Center, Audit Center, Agent Monitor, and Settings.

- **15 Synthetic Scenarios (`backend/app/services/scenario_service.py`):**
  Includes the primary `customer_segment` → `customer_tier` schema rename demo plus API rate limiting, expired credentials, DB connection failure, network interruption, memory exhaustion, unexpected nulls, duplicates, missing upstream data, bad transformation logic, false positive, compound multiple failures, conflicting evidence, unknown failure, and prompt injection in logs.

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL 16 (with portable SQLite fallback for zero-dependency local runs), LangGraph, NetworkX, scikit-learn, ReportLab, PyJWT, bcrypt.
- **Frontend:** React 18 (JSX), Vite, Tailwind CSS, React Router, Axios, React Flow (`@xyflow/react`), Recharts, Lucide.
- **Deployment:** Docker Compose (`postgres`, `backend`, `frontend`).

---

## Quickstart

### Option A: Local Development (No Docker Required)

1. **Backend:**
   ```powershell
   cd backend
   ..\.venv\Scripts\alembic.exe upgrade head
   ..\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend (separate terminal):**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
3. Open `http://localhost:5173`.

### Option B: Docker Compose (PostgreSQL + Backend + Frontend)

```bash
docker compose up --build
```

---

## Demo Reviewer Credentials (RBAC)

| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| `reviewer` | `reviewer` | `ReviewerPass!2026` | Approve / reject / request evidence |
| `analyst` | `analyst` | `AnalystPass!2026` | Intake & investigate (403 on approvals) |
| `viewer` | `viewer` | `ViewerPass!2026` | Read-only inspection |

---

## Running Verification Tests

```powershell
cd backend
..\.venv\Scripts\pytest.exe -v
```

```powershell
cd frontend
npm run build
```

---

## Deferred Post-Hackathon Integrations

Live Prometheus, OpenTelemetry Collector, OpenSearch, and pgvector connectors are intentionally deferred until post-demo deployment; all demo telemetry is explicitly labeled `SYNTHETIC` / `SIMULATED_READ_ONLY`.
