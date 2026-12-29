import React, { useEffect, useState } from 'react';
import { Clock, FileSearch, Sparkles } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { EvidenceDrawer } from '../components/EvidenceDrawer';
import { StatusBadge } from '../components/StatusBadge';

export function IncidentTimeMachine({ incidentId }) {
  const [timeline, setTimeline] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!incidentId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([seyonicApi.getTimeline(incidentId), seyonicApi.getEvidence(incidentId)])
      .then(([tml, evd]) => {
        setTimeline(tml);
        setEvidence(evd);
      })
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  if (!incidentId) return <EmptyState title="Select an incident" description="Pick an incident from the top bar to reconstruct its timeline." />;
  if (loading) return <LoadingState label="Reconstructing chronological timeline..." />;
  if (error) return <ErrorState message={error} />;

  const evidenceById = Object.fromEntries(evidence.map((e) => [e.id, e]));
  const filtered = timeline.filter((t) => {
    if (severityFilter !== 'ALL' && t.severity !== severityFilter) return false;
    if (search && !`${t.component} ${t.summary} ${t.event_type}`.toLowerCase().includes(search.toLowerCase())) {
      return false;
    }
    return true;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-[#F8FAFC]">Incident Time Machine</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            Chronological evidence stream & earliest abnormality marker for <span className="font-mono text-[#7C83FF]">{incidentId}</span>
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            placeholder="Filter component or summary..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-1.5 text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
          />
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded border border-[#1E2D44] bg-[#111B2B] px-2.5 py-1.5 text-xs text-[#F8FAFC]"
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="INFO">INFO</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No matching timeline events" description="Adjust filters or investigate this incident first." />
      ) : (
        <div className="relative space-y-3 border-l-2 border-[#1E2D44] pl-5 ml-3">
          {filtered.map((ev) => {
            const evdObj = evidenceById[ev.evidence_id];
            return (
              <div
                key={ev.id}
                className={`relative rounded-lg border p-4 ${
                  ev.is_earliest_abnormality
                    ? 'border-[#F97316]/60 bg-[#F97316]/5'
                    : 'border-[#1E2D44] bg-[#111B2B]'
                }`}
              >
                <span
                  className={`absolute -left-[27px] top-5 h-3 w-3 rounded-full border-2 border-[#080D18] ${
                    ev.is_earliest_abnormality ? 'bg-[#F97316]' : 'bg-[#7C83FF]'
                  }`}
                />
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-[#94A3B8]">#{ev.sequence_order}</span>
                    <span className="inline-flex items-center gap-1 font-mono text-xs text-[#F8FAFC]">
                      <Clock className="h-3 w-3 text-[#7C83FF]" />
                      {ev.event_time}
                    </span>
                    <span className="rounded bg-[#0D1422] px-2 py-0.5 font-mono text-xs text-[#38BDF8]">
                      {ev.component}
                    </span>
                    <StatusBadge value={ev.severity} />
                    {ev.is_earliest_abnormality && (
                      <span className="inline-flex items-center gap-1 rounded border border-[#F97316]/50 bg-[#F97316]/15 px-2 py-0.5 text-[11px] font-semibold text-[#F97316]">
                        <Sparkles className="h-3 w-3" /> EARLIEST ABNORMALITY
                      </span>
                    )}
                  </div>
                  {evdObj && (
                    <button
                      onClick={() => setSelectedEvidence(evdObj)}
                      className="inline-flex items-center gap-1 rounded border border-[#7C83FF]/40 bg-[#7C83FF]/10 px-2.5 py-1 font-mono text-[11px] text-[#7C83FF] hover:bg-[#7C83FF]/20"
                    >
                      <FileSearch className="h-3 w-3" /> {ev.evidence_id}
                    </button>
                  )}
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#F8FAFC]">{ev.summary}</p>
              </div>
            );
          })}
        </div>
      )}

      <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} />
    </div>
  );
}
