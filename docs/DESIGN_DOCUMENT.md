# Seyonic AI — Architecture & Design Document

**Version:** 1.0 (Level 2 Hackathon Solution)  
**Tagline:** *From Signal to Root Cause. From Diagnosis to Approved Action.*

---

## Page 1: Executive Vision & Non-Negotiable Safety Boundaries

### 1.1 Problem Statement
Modern data and microservice pipelines fail silently or noisily across loosely coupled producers and consumers—most notably during upstream schema drift, credential rotation mismatches, rate-limit bursts, and resource exhaustion. Conventional alert consoles dump raw logs without causal ordering, while unconstrained "self-healing" agents introduce severe operational and security risk by mutating production state on weak or spoofed telemetry.

### 1.2 Architectural Mandate: Investigate & Recommend Only
Seyonic AI separates **automated investigation** from **human change execution** through structural, enforceable controls:
- **Zero Write Tools:** `ReadOnlyToolRegistry` (`backend/app/security/readonly_guard.py`) enforces `access_mode == "READ_ONLY"` at registration and invocation time and blocks any tool name containing mutating keywords (`write`, `execute`, `deploy`, `restart`, `rollback`, `mutate`, `delete`, `update`, `shell`).
- **Locked Execution Flag:** `execution_permitted` is typed `Literal[False]` in API schemas (`backend/app/schemas.py`), hardcoded `False` in ORM records, and validated to reject (`HTTP 422`) any decision request attempting `execution_permitted=true`.
- **Mandatory Human Governance:** Reviewer actions require JWT authentication and `role == "reviewer"` (`HTTP 401`/`403` otherwise) and display the invariant banner: *"Approval records an engineering decision only. Seyonic AI does not execute remediation."*
- **Untrusted Data Treatment:** Logs, tickets, diffs, and database fields pass through `redactor.py` (secret/PII masking) and `prompt_injection.py` (directive neutralization + non-executable sandboxing).
- **Explicit Synthetic Labeling:** Simulated integrations and demo fixtures carry `is_synthetic=true` and `SYNTHETIC_READ_ONLY` trust metadata; deferred production connectors (Prometheus, OpenTelemetry, OpenSearch, pgvector) are never misrepresented as live.

---

## Page 2: 10-Agent LangGraph Pipeline & Routing Topology

Seyonic AI orchestrates ten specialized agents over one typed `InvestigationState` (`backend/app/agents/state.py`) compiled via LangGraph `StateGraph` (`backend/app/agents/graph.py`).

| Order | Agent | Responsibility | Key Technology |
| :---: | :--- | :--- | :--- |
| 1 | **Signal Observer** | Normalize source, timestamp, component, and redacted cues | Regex + Redactor + Injection Guard |
| 2 | **Incident Detector** | Filter false positives; classify severity & failure domain | `scikit-learn` TF-IDF + `MultinomialNB` |
| 3 | **Hypothesis Generator** | Produce competing causes with support/refute criteria | Domain-general SRE templates |
| 4 | **Evidence Investigator** | Retrieve `READ_ONLY` evidence with SHA-256 hash & trust tag | `ReadOnlyToolRegistry` |
| 5 | **Timeline Reconstructor** | Order events chronologically; flag earliest abnormality | Deterministic temporal sorting |
| 6 | **Dependency Analyst** | Compute upstream/downstream propagation and node states | `NetworkX` `DiGraph` |
| 7 | **Root Cause Intelligence** | Score hypotheses, build causal chain, compute confidence | Mechanism matching + Weighted formula |
| 8 | **Evidence Validator** | Verify cited evidence IDs; check contradictions & thresholds | Grounding gate + Loop router |
| 9 | **Remediation Advisor** | Produce action, risk matrix, validation & manual rollback | Advisory-only synthesis |
| 10 | **Approval Package Generator** | Compile JSON, Markdown, and ReportLab PDF artifacts | Redacted export pipeline |

### Conditional Graph Routing
1. **False Positive Short-Circuit (`2 -> END`):** If Agent 2 classifies the signal as benign transient noise with zero sustained impact, investigation terminates immediately as `FALSE_POSITIVE` (Agents 3–10 do not run).
2. **Evidence Retry Loop (`8 -> 4`, max 2 retries):** If Agent 8 detects weak coverage, missing upstream context, or unresolved contradictions on pass 1 or 2, it routes back to Agent 4 for wider read-only retrieval (maximum 3 total passes).
3. **Inconclusive Gate (`8 -> 10`, skipping 9):** If evidence remains weak, lacks direct causal evidence, or contains unresolved contradictions after pass 3, Agent 8 marks the diagnosis `INCONCLUSIVE`, skips Agent 9, and directs Agent 10 to emit an approval package with status `MORE_EVIDENCE_REQUIRED` and `recommendations = []`.
4. **Validated Advisory Path (`8 -> 9 -> 10`):** Only validated diagnoses (`CONFIRMED`, confidence ≥ `0.70`, zero fabricated IDs, zero unresolved contradictions) reach Agent 9 and enter `PENDING_HUMAN_APPROVAL`.

---

## Page 3: Quantitative Confidence, Graph Analytics & Security Model

### 3.1 Configurable Confidence Score Formula
Confidence is computed transparently in `backend/app/services/confidence.py` using environment-configurable weights (`CONFIDENCE_WEIGHT_*`):

$$\text{Score} = \text{clamp}_{[0,1]}\big(0.35 \cdot C_{\text{cov}} + 0.25 \cdot C_{\text{div}} + 0.25 \cdot C_{\text{tml}} + 0.15 \cdot C_{\text{cmp}} - 0.20 \cdot N_{\text{contradictions}}\big)$$

- **Evidence Coverage ($C_{\text{cov}}$, 0.35):** Ratio of cited direct evidence items supporting the causal chain.
- **Source Diversity ($C_{\text{div}}$, 0.25):** Distinct read-only telemetry sources corroborating the finding.
- **Timeline Consistency ($C_{\text{tml}}$, 0.25):** Whether the earliest abnormal event precedes or coincides with the alerting signal.
- **Completeness ($C_{\text{cmp}}$, 0.15):** Presence of earliest abnormality, multi-node topology context, direct evidence, and rejected alternative hypotheses.
- **Contradiction Penalty (-0.20 each):** Deducted per unresolved contradiction across sources (e.g., one source reporting `HEALTHY` while another reports `FAILING` for the same component).

Any score `< 0.70` or with `direct_evidence_count == 0` forces `INCONCLUSIVE`. Every UI and API response labels the score as an engineering heuristic, never proof.

### 3.2 NetworkX Failure Propagation & Evidence DNA
Agent 6 builds a `NetworkX.DiGraph` of upstream ancestors and downstream descendants around the failing component, labeling each node strictly from retrieved evidence as `HEALTHY`, `SUSPECTED_ORIGIN`, `CONFIRMED`, `IMPACTED`, or `UNKNOWN`. In the primary schema-drift demo (`SCN-SCHEMA-DRIFT-01`), `billing_ledger_sync` stays `HEALTHY`, `crm_ingest_api` is `CONFIRMED`, and `revenue_attribution_etl` / `executive_kpi_mart` are `IMPACTED`.

### 3.3 Security & Audit Controls
- **Redaction (`redactor.py`):** Masks Bearer/Basic tokens, JWTs, API keys (`sk-`, `AIza`, `ghp_`, `AKIA`), PEM private keys, connection-string passwords, emails, SSNs, phone numbers, and card digits on ingestion, evidence storage, package export, and audit logging.
- **Prompt Injection Guard (`prompt_injection.py`):** Neutralizes override/jailbreak/execution/SQL directives, marks `injection_detected=true`, downgrades trust to `UNTRUSTED_INJECTION_DETECTED`, and records `PROMPT_INJECTION_NEUTRALIZED` in `audit_logs`.
- **Tamper-Evident Audit Trail (`audit_service.py`):** Every login, intake, investigation, injection flag, and reviewer decision writes a SHA-256 `event_hash` row to `audit_logs`, searchable and exportable as JSON or CSV.

---

## Page 4: Data Model, API Surface, Enterprise UI & Verification

### 4.1 Relational Schema (15 Tables, Alembic Managed)
`users`, `scenarios`, `incidents`, `signals`, `evidence`, `hypotheses`, `timeline`, `dependencies`, `diagnoses`, `recommendations`, `approval_packages`, `approval_decisions`, `agent_runs`, `tool_calls`, `audit_logs`. Migrations target PostgreSQL 16 in Docker Compose and support portable SQLite for local development and automated `pytest` isolation.

### 4.2 REST API (`/api/v1`)
- **Intake & Lifecycle:** `POST /signals`, `POST /incidents`, `GET /incidents`, `GET /incidents/{id}`, `POST /incidents/{id}/investigate`, `POST /scenarios/{id}/run`.
- **Artifacts:** `GET /incidents/{id}/{evidence,timeline,dependencies,hypotheses,diagnosis,recommendations,approval-package}` plus `/approval-package/export?format=json|markdown|pdf`.
- **Approvals & Governance:** `GET /approval-packages`, `POST /approval-packages/{id}/decision` (reviewer JWT required), `GET /approval-packages/{id}/export`.
- **Telemetry & Audit:** `GET /stats`, `GET /agents/status`, `GET /agents/runs`, `GET /agents/tools`, `GET /audit`, `GET /audit/{incident_id}`, `GET /audit/export?format=json|csv`, `GET /health`, `GET /settings/status`.

### 4.3 Enterprise UI Design System
The React + Vite + Tailwind console applies a dark enterprise palette (`#080D18` canvas, `#0A1020` collapsible 250px/72px sidebar, `#0D1422` 64px top bar, `#111B2B`/`#172337` surfaces, `#7C83FF` accent, semantic status badges paired with Lucide icons, Inter typography, and JetBrains Mono for IDs/timestamps/hashes) across all 13 pages.

### 4.4 Deferred Roadmap & Test Coverage
Prometheus, OpenTelemetry, OpenSearch, and pgvector connectors are intentionally deferred behind the read-only adapter interface until post-demo production hardening. Automated `pytest` suites verify all 15 scenario fixtures, zero write tools, `execution_permitted=false` invariants, evidence ID validation, redaction, injection neutralization, reviewer RBAC, and export formats.
