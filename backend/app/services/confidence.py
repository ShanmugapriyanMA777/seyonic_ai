"""Configurable confidence scoring engine with explicit breakdown and disclaimer."""

from dataclasses import dataclass
from typing import Any
from app.config import get_settings


@dataclass(frozen=True)
class ConfidenceWeights:
    evidence_coverage: float = 0.35
    source_diversity: float = 0.25
    timeline_consistency: float = 0.25
    completeness: float = 0.15
    contradiction_penalty: float = 0.20
    threshold: float = 0.70

    @classmethod
    def from_settings(cls) -> "ConfidenceWeights":
        s = get_settings()
        return cls(
            evidence_coverage=s.confidence_weight_coverage,
            source_diversity=s.confidence_weight_diversity,
            timeline_consistency=s.confidence_weight_timeline,
            completeness=s.confidence_weight_completeness,
            contradiction_penalty=s.confidence_contradiction_penalty,
            threshold=s.confidence_threshold,
        )


def clamp_01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def compute_confidence(
    *,
    evidence_coverage: float,
    source_diversity: float,
    timeline_consistency: float,
    completeness: float,
    unresolved_contradictions: int,
    direct_evidence_count: int,
    weights: ConfidenceWeights | None = None,
) -> dict[str, Any]:
    """
    Compute confidence score:
    Score = 0.35*coverage + 0.25*diversity + 0.25*timeline + 0.15*completeness - 0.20*contradictions
    Clamped to [0, 1]. Below 0.70 or without direct evidence => INCONCLUSIVE.
    """
    w = weights or ConfidenceWeights.from_settings()
    cov = clamp_01(evidence_coverage)
    div = clamp_01(source_diversity)
    tml = clamp_01(timeline_consistency)
    cmp = clamp_01(completeness)
    contradictions = max(0, int(unresolved_contradictions))

    raw_weighted = (
        w.evidence_coverage * cov
        + w.source_diversity * div
        + w.timeline_consistency * tml
        + w.completeness * cmp
    )
    penalty = w.contradiction_penalty * contradictions
    final_score = round(clamp_01(raw_weighted - penalty), 4)

    has_direct_evidence = direct_evidence_count > 0
    meets_threshold = final_score >= w.threshold and has_direct_evidence

    return {
        "score": final_score,
        "meets_threshold": meets_threshold,
        "threshold": w.threshold,
        "has_direct_evidence": has_direct_evidence,
        "direct_evidence_count": direct_evidence_count,
        "factors": {
            "evidence_coverage": round(cov, 4),
            "source_diversity": round(div, 4),
            "timeline_consistency": round(tml, 4),
            "completeness": round(cmp, 4),
        },
        "weights": {
            "evidence_coverage": w.evidence_coverage,
            "source_diversity": w.source_diversity,
            "timeline_consistency": w.timeline_consistency,
            "completeness": w.completeness,
            "contradiction_penalty": w.contradiction_penalty,
        },
        "unresolved_contradictions": contradictions,
        "contradiction_penalty_total": round(penalty, 4),
        "raw_weighted_score": round(raw_weighted, 4),
        "disclaimer": (
            "Heuristic quantitative confidence score over retrieved read-only evidence; "
            "this score assists engineering review and is never proof of root cause."
        ),
    }
