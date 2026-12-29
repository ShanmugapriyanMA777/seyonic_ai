import React, { useEffect, useState } from 'react';
import { Lock, RotateCcw, ShieldAlert } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { ApprovalDisclaimerBanner } from '../components/ApprovalDisclaimerBanner';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

export function RemediationAdvisor({ incidentId }) {
  const [recs, setRecs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!incidentId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    seyonicApi
      .getRecommendations(incidentId)
      .then(setRecs)
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  if (!incidentId) return <EmptyState title="Select an incident" />;
  if (loading) return <LoadingState label="Loading advisory recommendations..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-[#F8FAFC]">Remediation Advisor</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            Advisory plans, risk matrix, validation checks, and manual rollback steps.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded border border-[#22C55E]/40 bg-[#22C55E]/10 px-3 py-1 font-mono text-xs text-[#22C55E]">
          <Lock className="h-3.5 w-3.5" /> ADVISORY ONLY · NO EXECUTOR
        </span>
      </div>

      <ApprovalDisclaimerBanner />

      {recs.length === 0 ? (
        <EmptyState
          title="No recommendations issued"
          description="Agent 9 (Remediation Advisor) is skipped whenever a diagnosis is INCONCLUSIVE or FALSE_POSITIVE. Check Approval Center for MORE_EVIDENCE_REQUIRED details."
        />
      ) : (
        <div className="space-y-5">
          {recs.map((rec) => (
            <div key={rec.id} className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="font-mono text-xs text-[#7C83FF]">{rec.id}</div>
                  <h2 className="mt-1 text-base font-semibold text-[#F8FAFC]">{rec.action}</h2>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge value={rec.risk?.level || 'MEDIUM'} />
                  <span className="rounded border border-[#1E2D44] bg-[#0D1422] px-2.5 py-1 font-mono text-[11px] text-[#94A3B8]">
                    execution_permitted: {String(rec.execution_permitted)}
                  </span>
                </div>
              </div>

              <div className="rounded border border-[#1E2D44] bg-[#0D1422] p-3.5 text-xs text-[#F8FAFC]">
                <span className="font-semibold text-[#94A3B8]">Rationale: </span>
                {rec.rationale}
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs">
                {/* Impact & Risk Matrix */}
                <div className="rounded-lg border border-[#1E2D44] bg-[#0D1422] p-4 space-y-2">
                  <div className="flex items-center gap-1.5 font-semibold text-[#F8FAFC]">
                    <ShieldAlert className="h-4 w-4 text-[#F97316]" /> Impact & Risk Matrix
                  </div>
                  <p className="text-[#94A3B8]">{rec.impact?.summary}</p>
                  <div className="grid grid-cols-3 gap-2 pt-1 font-mono text-[11px]">
                    <div className="rounded border border-[#1E2D44] bg-[#111B2B] p-2">
                      <div className="text-[#94A3B8]">Probability</div>
                      <div className="text-[#F8FAFC]">{rec.risk?.matrix?.probability || rec.risk?.likelihood}</div>
                    </div>
                    <div className="rounded border border-[#1E2D44] bg-[#111B2B] p-2">
                      <div className="text-[#94A3B8]">Severity</div>
                      <div className="text-[#F8FAFC]">{rec.risk?.matrix?.severity || rec.risk?.impact_severity}</div>
                    </div>
                    <div className="rounded border border-[#1E2D44] bg-[#111B2B] p-2">
                      <div className="text-[#94A3B8]">Blast Radius</div>
                      <div className="text-[#F8FAFC]">{rec.risk?.blast_radius}</div>
                    </div>
                  </div>
                </div>

                {/* Rollback & Triggers */}
                <div className="rounded-lg border border-[#1E2D44] bg-[#0D1422] p-4 space-y-2">
                  <div className="flex items-center gap-1.5 font-semibold text-[#F8FAFC]">
                    <RotateCcw className="h-4 w-4 text-[#38BDF8]" /> Manual Rollback Plan
                  </div>
                  <p className="text-[#94A3B8]">{rec.rollback?.strategy}</p>
                  <ul className="list-disc pl-4 space-y-1 text-[#F8FAFC]">
                    {(rec.rollback?.steps || []).map((st, idx) => (
                      <li key={idx}>{st}</li>
                    ))}
                  </ul>
                  <div className="pt-1 text-[11px] text-[#FACC15]">
                    Triggers: {(rec.rollback_triggers || []).join(' · ')}
                  </div>
                </div>
              </div>

              {/* Preconditions, Validation & Success Criteria */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
                <div className="rounded border border-[#1E2D44] bg-[#0D1422] p-3">
                  <div className="font-semibold text-[#F8FAFC]">Preconditions</div>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-[#94A3B8]">
                    {(rec.preconditions || []).map((p, i) => (
                      <li key={i}>{p}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded border border-[#1E2D44] bg-[#0D1422] p-3">
                  <div className="font-semibold text-[#F8FAFC]">Validation Checks</div>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-[#94A3B8]">
                    {[...(rec.validation?.pre_change_checks || []), ...(rec.validation?.post_change_checks || [])].map(
                      (v, i) => (
                        <li key={i}>{v}</li>
                      )
                    )}
                  </ul>
                </div>
                <div className="rounded border border-[#1E2D44] bg-[#0D1422] p-3">
                  <div className="font-semibold text-[#F8FAFC]">Success Criteria</div>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-[#22C55E]">
                    {(rec.success_criteria || []).map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
