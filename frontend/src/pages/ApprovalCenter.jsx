import React, { useEffect, useState } from 'react';
import { Check, Download, HelpCircle, Lock, X } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { ApprovalDisclaimerBanner } from '../components/ApprovalDisclaimerBanner';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

export function ApprovalCenter({ onRefresh }) {
  const { user } = useAuth();
  const [packages, setPackages] = useState([]);
  const [selectedPkg, setSelectedPkg] = useState(null);
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadPackages = async () => {
    try {
      setError('');
      const list = await seyonicApi.listApprovalPackages();
      setPackages(list);
      if (list.length > 0) {
        const current = selectedPkg ? list.find((p) => p.id === selectedPkg.id) : null;
        setSelectedPkg(current || list[0]);
      }
    } catch (e) {
      setError(e?.response?.data?.detail || e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPackages();
  }, []);

  const handleDecision = async (decision) => {
    if (!selectedPkg) return;
    setSubmitting(true);
    setError('');
    try {
      const updated = await seyonicApi.submitApprovalDecision(selectedPkg.id, {
        decision,
        comment: comment || `Engineering decision: ${decision}`,
        execution_permitted: false,
      });
      setComment('');
      setSelectedPkg(updated);
      await loadPackages();
      if (onRefresh) onRefresh();
    } catch (e) {
      setError(e?.response?.data?.detail || e.message || 'Decision failed');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState label="Loading approval packages..." />;

  const isReviewer = user?.role === 'reviewer';

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-[#F8FAFC]">Approval Center</h1>
        <p className="mt-0.5 text-xs text-[#94A3B8]">
          Human governance queue for diagnosis validation, engineering sign-off, and exportable packages.
        </p>
      </div>

      <ApprovalDisclaimerBanner />

      {error && <ErrorState message={error} />}

      {packages.length === 0 ? (
        <EmptyState title="No approval packages generated yet" description="Investigate an incident to generate an approval package." />
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          {/* Package Queue */}
          <div className="space-y-2.5">
            {packages.map((pkg) => (
              <button
                key={pkg.id}
                onClick={() => setSelectedPkg(pkg)}
                className={`w-full rounded-lg border p-3.5 text-left transition-colors ${
                  selectedPkg?.id === pkg.id
                    ? 'border-[#7C83FF] bg-[#172337]'
                    : 'border-[#1E2D44] bg-[#111B2B] hover:bg-[#172337]/60'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-[#7C83FF]">{pkg.id}</span>
                  <StatusBadge value={pkg.status} />
                </div>
                <div className="mt-1.5 text-xs font-medium text-[#F8FAFC] line-clamp-2">
                  {pkg.summary}
                </div>
                <div className="mt-2 font-mono text-[10px] text-[#94A3B8]">
                  Incident: {pkg.incident_id}
                </div>
              </button>
            ))}
          </div>

          {/* Package Detail & Decision Panel */}
          {selectedPkg && (
            <div className="lg:col-span-2 space-y-4 rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1E2D44] pb-4">
                <div>
                  <div className="font-mono text-xs text-[#7C83FF]">
                    {selectedPkg.id} · Incident {selectedPkg.incident_id}
                  </div>
                  <div className="mt-1 flex items-center gap-2">
                    <StatusBadge value={selectedPkg.status} />
                    <span className="font-mono text-[11px] text-[#22C55E]">
                      execution_permitted: false
                    </span>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  {['json', 'markdown', 'pdf'].map((fmt) => (
                    <a
                      key={fmt}
                      href={seyonicApi.getPackageExportUrl(selectedPkg.id, fmt)}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded border border-[#1E2D44] bg-[#0D1422] px-2.5 py-1.5 font-mono text-xs uppercase text-[#F8FAFC] hover:border-[#7C83FF]"
                    >
                      <Download className="h-3.5 w-3.5 text-[#7C83FF]" />
                      {fmt}
                    </a>
                  ))}
                </div>
              </div>

              {/* Reviewer Decision Form */}
              <div className="rounded-lg border border-[#1E2D44] bg-[#0D1422] p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-[#F8FAFC]">Record Engineering Decision</span>
                  {!isReviewer && (
                    <span className="inline-flex items-center gap-1 text-[11px] text-[#FACC15]">
                      <Lock className="h-3 w-3" /> Sign in as Reviewer role to decide
                    </span>
                  )}
                </div>
                <textarea
                  rows={2}
                  placeholder="Enter engineering review comments (redacted on save)..."
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  disabled={!isReviewer || submitting}
                  className="w-full rounded border border-[#1E2D44] bg-[#080D18] px-3 py-2 text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none disabled:opacity-50"
                />
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => handleDecision('APPROVED')}
                    disabled={!isReviewer || submitting}
                    className="inline-flex items-center gap-1.5 rounded bg-[#22C55E]/20 border border-[#22C55E]/50 px-3 py-1.5 text-xs font-medium text-[#22C55E] hover:bg-[#22C55E]/30 disabled:opacity-40"
                  >
                    <Check className="h-3.5 w-3.5" /> Approve Advisory
                  </button>
                  <button
                    onClick={() => handleDecision('REJECTED')}
                    disabled={!isReviewer || submitting}
                    className="inline-flex items-center gap-1.5 rounded bg-[#EF4444]/20 border border-[#EF4444]/50 px-3 py-1.5 text-xs font-medium text-[#EF4444] hover:bg-[#EF4444]/30 disabled:opacity-40"
                  >
                    <X className="h-3.5 w-3.5" /> Reject
                  </button>
                  <button
                    onClick={() => handleDecision('MORE_EVIDENCE_REQUIRED')}
                    disabled={!isReviewer || submitting}
                    className="inline-flex items-center gap-1.5 rounded bg-[#FACC15]/20 border border-[#FACC15]/50 px-3 py-1.5 text-xs font-medium text-[#FACC15] hover:bg-[#FACC15]/30 disabled:opacity-40"
                  >
                    <HelpCircle className="h-3.5 w-3.5" /> Request More Evidence
                  </button>
                </div>
              </div>

              {/* Decision Audit History */}
              {(selectedPkg.decisions || []).length > 0 && (
                <div className="space-y-2">
                  <div className="text-xs font-semibold text-[#F8FAFC]">Recorded Decisions</div>
                  {selectedPkg.decisions.map((d) => (
                    <div key={d.id} className="rounded border border-[#1E2D44] bg-[#0D1422] p-3 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-[#7C83FF]">
                          {d.reviewer_username} ({d.reviewer_role})
                        </span>
                        <StatusBadge value={d.decision} />
                      </div>
                      <p className="mt-1 text-[#F8FAFC]">{d.comment}</p>
                      <div className="mt-1 font-mono text-[10px] text-[#94A3B8]">
                        {d.created_at} · execution_permitted={String(d.execution_permitted)}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Markdown Preview */}
              <div>
                <div className="mb-1.5 text-xs font-semibold text-[#94A3B8]">Package Document Preview</div>
                <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-lg border border-[#1E2D44] bg-[#080D18] p-4 font-mono text-[11px] leading-relaxed text-[#F8FAFC]">
                  {selectedPkg.package_markdown}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
