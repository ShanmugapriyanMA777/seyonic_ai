# AI Usage & Telemetry Transparency Declaration

## 1. Synthetic Telemetry & Simulated Connectors
- **Deterministic Demo Mode (`MODEL_MODE=deterministic`):** Seyonic AI runs end-to-end without any external or paid LLM API keys. Signal classification uses local `scikit-learn` (`TfidfVectorizer` + `MultinomialNB`), dependency propagation uses local `NetworkX`, and evidence investigation reads local synthetic fixtures.
- **Synthetic Labeling:** All 15 bundled scenario fixtures (`SCN-SCHEMA-DRIFT-01` through `SCN-PROMPT-INJECTION-15`) and default read-only connectors (`Telemetry & Log Store`, `Schema & Lineage Registry`, `Git Diff Inspector`) are synthetic simulations and are explicitly tagged `is_synthetic: true` and `SYNTHETIC_READ_ONLY` in the database, API responses, exports, and UI header.
- **Deferred Live Integrations:** Prometheus, OpenTelemetry, OpenSearch, and pgvector integrations are documented as deferred post-demo modules and are not represented as live connections.

## 2. Safety & Evidence Integrity Controls
- **No Unverified Metrics:** All dashboard counts, confidence breakdowns, timelines, and reasoning traces are computed strictly from persisted database rows created during actual test and investigation runs.
- **No Remediation Execution:** Seyonic AI has no write tools, no remediation executor, and no live infrastructure credentials. `execution_permitted` is structurally locked to `false`.
- **AI Assistance Declaration:** This codebase, documentation, and verification suite were authored with AI engineering assistance (Antigravity / Gemini) under direct deterministic verification via `pytest` and Vite production builds.
