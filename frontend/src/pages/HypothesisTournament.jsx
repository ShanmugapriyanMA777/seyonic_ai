import React, { useEffect, useState } from 'react';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { EvidenceDrawer } from '../components/EvidenceDrawer';
import { StatusBadge } from '../components/StatusBadge';

export function HypothesisTournament({ incidentId }) {
  const [hypotheses, setHypotheses] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!incidentId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([seyonicApi.getHypotheses(incidentId), seyonicApi.getEvidence(incidentId)])
      .then(([hyps, evds]) => {
        setHypotheses(hyps);
        setEvidence(evds);
      })
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  if (!incidentId) return <EmptyState title="Select an incident" />;
  if (loading) return <LoadingState label="Scoring competing hypotheses..." />;
  if (error) return <ErrorState message={error} />;
  if (hypotheses.length === 0) return <EmptyState title="No hypotheses generated yet" />;

  const evidenceMap = Object.fromEntries(evidence.map((e) => [e.id, e]));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-[#F8FAFC]">Hypothesis Tournament</h1>
        <p className="mt-0.5 text-xs text-[#94A3B8]">
          Competing root-cause candidates evaluated strictly against retrieved evidence IDs.
        </p>
      </div>

      <div className="space-y-4">
        {hypotheses.map((h) => (
          <div key={h.id} className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="font-mono text-xs text-[#7C83FF]">
                  {h.id} · {h.category}
                </div>
                <h2 className="mt-0.5 text-sm font-semibold text-[#F8FAFC]">{h.title}</h2>
              </div>
              <div className="flex items-center gap-3">
                <span className="font-mono text-sm font-semibold text-[#F8FAFC]">
                  Score: {(h.score * 100).toFixed(0)}%
                </span>
                <StatusBadge value={h.status} />
              </div>
            </div>

            <p className="text-xs text-[#94A3B8]">{h.description}</p>

            <div className="rounded border border-[#1E2D44] bg-[#0D1422] p-3 text-xs text-[#F8FAFC]">
              <span className="font-semibold text-[#94A3B8]">Evaluation Rationale: </span>
              {h.rationale}
            </div>

            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 text-xs">
              <div className="rounded border border-[#22C55E]/25 bg-[#22C55E]/5 p-3">
                <div className="font-medium text-[#22C55E]">Supporting Evidence</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {(h.supporting_evidence_ids || []).length === 0 ? (
                    <span className="text-[#94A3B8]">None</span>
                  ) : (
                    h.supporting_evidence_ids.map((eid) => (
                      <button
                        key={eid}
                        onClick={() => setSelectedEvidence(evidenceMap[eid] || null)}
                        className="rounded border border-[#22C55E]/40 bg-[#0D1422] px-2 py-0.5 font-mono text-[11px] text-[#22C55E] hover:bg-[#172337]"
                      >
                        {eid}
                      </button>
                    ))
                  )}
                </div>
              </div>
              <div className="rounded border border-[#EF4444]/25 bg-[#EF4444]/5 p-3">
                <div className="font-medium text-[#EF4444]">Refuting Evidence</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {(h.refuting_evidence_ids || []).length === 0 ? (
                    <span className="text-[#94A3B8]">None</span>
                  ) : (
                    h.refuting_evidence_ids.map((eid) => (
                      <button
                        key={eid}
                        onClick={() => setSelectedEvidence(evidenceMap[eid] || null)}
                        className="rounded border border-[#EF4444]/40 bg-[#0D1422] px-2 py-0.5 font-mono text-[11px] text-[#EF4444] hover:bg-[#172337]"
                      >
                        {eid}
                      </button>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} />
    </div>
  );
}
