import React from 'react';
import { Info } from 'lucide-react';

export function ConfidenceBreakdown({ breakdown }) {
  if (!breakdown) return null;
  const factors = breakdown.factors || {};
  const weights = breakdown.weights || {};
  const score = breakdown.score ?? 0;
  const threshold = breakdown.threshold ?? 0.7;

  const rows = [
    { key: 'evidence_coverage', label: 'Evidence Coverage', weight: weights.evidence_coverage ?? 0.35 },
    { key: 'source_diversity', label: 'Source Diversity', weight: weights.source_diversity ?? 0.25 },
    { key: 'timeline_consistency', label: 'Timeline Consistency', weight: weights.timeline_consistency ?? 0.25 },
    { key: 'completeness', label: 'Investigation Completeness', weight: weights.completeness ?? 0.15 },
  ];

  return (
    <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-[#F8FAFC]">Confidence Score Breakdown</h3>
          <p className="text-xs text-[#94A3B8]">
            Threshold: {(threshold * 100).toFixed(0)}% · Direct evidence items: {breakdown.direct_evidence_count ?? 0}
          </p>
        </div>
        <div
          className={`font-mono text-2xl font-semibold ${
            score >= threshold && breakdown.has_direct_evidence ? 'text-[#22C55E]' : 'text-[#FACC15]'
          }`}
        >
          {(score * 100).toFixed(1)}%
        </div>
      </div>

      <div className="space-y-2.5">
        {rows.map((r) => {
          const val = factors[r.key] ?? 0;
          return (
            <div key={r.key}>
              <div className="flex justify-between text-xs">
                <span className="text-[#94A3B8]">
                  {r.label} <span className="font-mono text-[10px]">(w={r.weight})</span>
                </span>
                <span className="font-mono text-[#F8FAFC]">{(val * 100).toFixed(0)}%</span>
              </div>
              <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[#0D1422]">
                <div
                  className="h-full rounded-full bg-[#7C83FF]"
                  style={{ width: `${Math.min(100, Math.round(val * 100))}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 text-xs">
        <span className="text-[#94A3B8]">
          Unresolved Contradictions ({breakdown.unresolved_contradictions ?? 0} × -{weights.contradiction_penalty ?? 0.2})
        </span>
        <span className="font-mono text-[#EF4444]">
          -{(breakdown.contradiction_penalty_total ?? 0).toFixed(2)}
        </span>
      </div>

      <div className="flex items-start gap-2 rounded border border-[#38BDF8]/25 bg-[#38BDF8]/5 p-2.5 text-[11px] text-[#94A3B8]">
        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#38BDF8]" />
        <span>
          {breakdown.disclaimer ||
            'Quantitative heuristic over retrieved evidence; never proof of root cause.'}
        </span>
      </div>
    </div>
  );
}
