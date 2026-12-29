"""Agent 2: Incident Detector — classifies genuine vs false positive, severity, and failure domain using scikit-learn."""

import time
from functools import lru_cache
from typing import Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from app.agents.state import InvestigationState

# General SRE operational archetypes (not tied to any scenario IDs)
TRAINING_CORPUS: list[tuple[str, str]] = [
    ("KeyError missing column schema version changed field renamed contract mismatch", "SCHEMA_CONTRACT"),
    ("SchemaCompatibilityException column dropped renamed avro schema mismatch keyerror", "SCHEMA_CONTRACT"),
    ("HTTP 429 Too Many Requests rate limit exceeded quota retry storm backoff", "RATE_LIMITING"),
    ("429 throttle limit burst traffic quota exhausted upstream api requests", "RATE_LIMITING"),
    ("401 Unauthorized token expired certificate expired invalid credentials secret", "AUTH_CREDENTIALS"),
    ("TLS handshake expired cert auth failed rotated key mismatch authentication", "AUTH_CREDENTIALS"),
    ("psycopg2 OperationalError connection refused connection pool exhausted db timeout", "DATABASE_CONNECTIVITY"),
    ("FATAL remaining connection slots reserved database connection failed postgres", "DATABASE_CONNECTIVITY"),
    ("ETIMEDOUT packet loss dns lookup failed network unreachable socket reset", "NETWORK_PARTITION"),
    ("connection reset by peer gateway timeout 504 upstream unreachable network", "NETWORK_PARTITION"),
    ("OOMKilled exit code 137 memory limit exceeded out of memory heap exhausted", "MEMORY_EXHAUSTION"),
    ("MemoryError container memory saturation rss spike crash killed", "MEMORY_EXHAUSTION"),
    ("NullPointerException unexpected null value NOT NULL constraint violation NoneType", "DATA_QUALITY_NULLS"),
    ("unexpected null values in non-null field NoneType attribute error", "DATA_QUALITY_NULLS"),
    ("duplicate key violates unique constraint idempotency primary key collision", "DATA_QUALITY_DUPLICATES"),
    ("duplicate records ingested violating primary key uniqueness check", "DATA_QUALITY_DUPLICATES"),
    ("0 rows ingested missing upstream partition NoSuchKey file not found sla miss", "UPSTREAM_DATA_MISSING"),
    ("missing upstream dataset partition file not found zero rows delivered", "UPSTREAM_DATA_MISSING"),
    ("ZeroDivisionError negative revenue calculation bug bad transformation logic", "TRANSFORMATION_LOGIC"),
    ("faulty transformation logic arithmetic exception off by one formula bug", "TRANSFORMATION_LOGIC"),
    ("self recovered transient health check blip 0 errors maintenance window test alert", "BENIGN_NOISE"),
    ("synthetic probe recovered within 2 seconds no customer impact false alarm", "BENIGN_NOISE"),
]


@lru_cache(maxsize=1)
def _get_domain_classifier() -> tuple[Pipeline, TfidfVectorizer, Any, list[str]]:
    texts = [t for t, _ in TRAINING_CORPUS]
    labels = [lbl for _, lbl in TRAINING_CORPUS]
    clf = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
            ("nb", MultinomialNB(alpha=0.1)),
        ]
    )
    clf.fit(texts, labels)
    vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
    corpus_matrix = vec.fit_transform(texts)
    return clf, vec, corpus_matrix, labels


def run_incident_detector(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    sig = state.get("normalized_signal", {})
    raw_payload = state.get("raw_signal", {}).get("raw_payload", {})
    summary_text = f"{sig.get('summary', '')} {raw_payload}".strip()

    clf, vec, corpus_matrix, corpus_labels = _get_domain_classifier()
    probs = clf.predict_proba([summary_text])[0]
    classes = list(clf.classes_)
    best_idx = int(probs.argmax())
    predicted_domain = classes[best_idx]
    confidence = float(probs[best_idx])

    sims = cosine_similarity(vec.transform([summary_text]), corpus_matrix)[0]
    max_sim = float(sims.max()) if len(sims) else 0.0

    lowered = summary_text.lower()
    recovered = bool(sig.get("recovered", False)) or (
        "self-recovered" in lowered or "false alarm" in lowered or "auto-recovered" in lowered or "test alert" in lowered
    )
    zero_impact = (
        isinstance(raw_payload, dict)
        and raw_payload.get("failed_records") == 0
        and raw_payload.get("error_rate") == 0.0
    )

    is_false_positive = bool(
        (predicted_domain == "BENIGN_NOISE" and max_sim > 0.12)
        or (recovered and ("no customer impact" in lowered or zero_impact))
    )

    if is_false_positive:
        failure_domain = "BENIGN_NOISE"
        severity = "LOW"
        rationale = (
            "Signal shows transient self-recovery / benign health check with zero sustained error impact; "
            "classified as FALSE_POSITIVE."
        )
    else:
        if max_sim < 0.05 or "unknown" in lowered or "intermittent unattributed" in lowered:
            failure_domain = "UNKNOWN"
        else:
            failure_domain = predicted_domain
        severity = sig.get("severity_hint", "MEDIUM")
        if severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
            severity = "MEDIUM"
        rationale = (
            f"Classified genuine incident in domain {failure_domain} "
            f"(nb_prob={confidence:.2f}, max_sim={max_sim:.2f}, severity={severity})."
        )

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "incident_detector",
            "agent_order": 2,
            "attempt": 1,
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Normalized signal for {sig.get('component')}",
            "output_summary": (
                f"false_positive={is_false_positive}, domain={failure_domain}, "
                f"severity={severity}, score={confidence:.2f}"
            ),
        }
    )

    return {
        "is_false_positive": is_false_positive,
        "failure_domain": failure_domain,
        "severity": severity,
        "detector_confidence": round(confidence, 4),
        "detector_rationale": rationale,
        "agent_runs": runs,
    }
