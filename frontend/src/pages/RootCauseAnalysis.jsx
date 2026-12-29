import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, FileSearch } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { ConfidenceBreakdown } from '../components/ConfidenceBreakdown';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { EvidenceDrawer } from '../components/EvidenceDrawer';
import { StatusBadge } from '../components/StatusBadge';

export function RootCauseAnalysis({ incidentId }) {
  const [diagnosis, setDiagnosis] = useState(null);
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
    Promise.all([seyonicApi.getDiagnosis(incidentId), seyonicApi.getEvidence(incidentId)])
      .then(([d, evd]) => {
        setDiagnosis(d);
        setEvidence(evd);
      })
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  if (!incidentId) return <EmptyState title="Select an incident" />;
  if (loading) return <LoadingState label="Loading Root Cause Analysis..." />;
  if (error) return <ErrorState message={error} />;
  if (!diagnosis) return <EmptyState title="No diagnosis recorded" description="This incident may be a false positive or has not completed Agents 7-8." />;

  const evdMap = Object.fromEntries(evidence.map((e) => [e.id, e]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-[#F8FAFC]">Root Cause Analysis</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            Validated causal chain, rejected hypotheses, evidence gaps, and confidence breakdown.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge value={diagnosis.status} />
          <span className="inline-flex items-center gap-1 rounded border border-[#1E2D44] bg-[#111B2B] px-2.5 py-1 text-xs">
            {diagnosis.is_validated ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5 text-[#22C55E]" /> Evidence Validated
              </>
            ) : (
              <>
                <AlertCircle className="h-3.5 w-3.5 text-[#FACC15]" /> Unconfirmed / Gaps
              </>
            )}
          </span>
        </div>
      </div>

      {/* Statement + Confidence Breakdown */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5 space-y-4">
          <div>
            <div className="text-xs font-medium uppercase tracking-wider text-[#94A3B8]">
              Root Cause Statement
            </div>
            <p className="mt-2 text-sm leading-relaxed text-[#F8FAFC]">
              {diagnosis.root_cause_statement}
            </p>
          </div>
          <div className="rounded border border-[#1E2D44] bg-[#0D1422] p-3 text-xs text-[#94A3B8]">
            <span className="font-semibold text-[#F8FAFC]">Validator Notes: </span>
            {diagnosis.validation_notes}
          </div>
          <div>
            <div className="mb-1.5 text-xs font-medium text-[#94A3B8]">Cited Evidence IDs</div>
            <div className="flex flex-wrap gap-1.5">
              {(diagnosis.cited_evidence_ids || []).length === 0 ? (
                <span className="text-xs text-[#94A3B8]">None</span>
              ) : (
                diagnosis.cited_evidence_ids.map((eid) => (
                  <button
                    key={eid}
                    onClick={() => setSelectedEvidence(evdMap[eid] || null)}
                    className="inline-flex items-center gap-1 rounded border border-[#7C83FF]/40 bg-[#7C83FF]/10 px-2.5 py-1 font-mono text-xs text-[#7C83FF] hover:bg-[#7C83FF]/20"
                  >
                    <FileSearch className="h-3 w-3" /> {eid}
                  </button>
                ))
              )}
            </div>
          </div>
        </div>

        <ConfidenceBreakdown breakdown={diagnosis.confidence_breakdown} />
      </div>

      {/* Causal Chain */}
      <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5">
        <h2 className="text-sm font-semibold text-[#F8FAFC]">Causal Chain</h2>
        <div className="mt-3 space-y-3">
          {(diagnosis.causal_chain || []).length === 0 ? (
            <p className="text-xs text-[#94A3B8]">No confirmed causal steps established.</p>
          ) : (
            diagnosis.causal_chain.map((step) => (
              <div
                key={step.step}
                className="flex flex-wrap items-start justify-between gap-3 rounded-lg border border-[#1E2D44] bg-[#0D1422] p-3.5 text-xs"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-[#7C83FF]/20 px-2 py-0.5 font-mono text-[#7C83FF]">
                      Step {step.step}
                    </span>
                    <span className="font-mono font-semibold text-[#F8FAFC]">{step.component}</span>
                    <span className="font-mono text-[#94A3B8]">{step.event_time}</span>
                  </div>
                  <p className="text-[#F8FAFC]">{step.description}</p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(step.evidence_ids || []).map((eid) => (
                    <button
                      key={eid}
                      onClick={() => setSelectedEvidence(evdMap[eid] || null)}
                      className="rounded border border-[#38BDF8]/40 bg-[#38BDF8]/10 px-2 py-0.5 font-mono text-[11px] text-[#38BDF8] hover:bg-[#38BDF8]/20"
                    >
                      {eid}
                    </button>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Rejected Hypotheses + Missing Evidence */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Rejected Hypotheses</h2>
          <div className="mt-3 space-y-2.5 text-xs">
            {(diagnosis.rejected_hypotheses || []).length === 0 ? (
              <p className="text-[#94A3B8]">None recorded.</p>
            ) : (
              diagnosis.rejected_hypotheses.map((r, i) => (
                <div key={i} className="rounded border border-[#1E2D44] bg-[#0D1422] p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[#F8FAFC]">{r.title}</span>
                    <StatusBadge value={r.status} />
                  </div>
                  <p className="mt-1 text-[#94A3B8]">{r.rationale}</p>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Missing Evidence & Gaps</h2>
          <div className="mt-3 space-y-2 text-xs">
            {(diagnosis.missing_evidence || []).length === 0 ? (
              <p className="text-[#22C55E]">No critical evidence gaps detected.</p>
            ) : (
              diagnosis.missing_evidence.map((gap, i) => (
                <div key={i} className="rounded border border-[#FACC15]/30 bg-[#FACC15]/5 p-3 text-[#F8FAFC]">
                  {gap}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} />
    </div>
  );
}
