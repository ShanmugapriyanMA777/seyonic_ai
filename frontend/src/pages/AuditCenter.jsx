import React, { useEffect, useState } from 'react';
import { Download, Search } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

export function AuditCenter() {
  const [logs, setLogs] = useState([]);
  const [q, setQ] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadLogs = async () => {
    setLoading(true);
    try {
      setError('');
      const params = {};
      if (q.trim()) params.q = q.trim();
      if (statusFilter) params.status = statusFilter;
      const data = await seyonicApi.listAudit(params);
      setLogs(data);
    } catch (e) {
      setError(e?.response?.data?.detail || e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, [statusFilter]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-[#F8FAFC]">Audit Center</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            Immutable SHA-256 hashed audit trail of every signal, agent run, injection flag, and approval decision.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <a
            href={seyonicApi.getAuditExportUrl('json')}
            className="inline-flex items-center gap-1.5 rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-1.5 font-mono text-xs text-[#F8FAFC] hover:border-[#7C83FF]"
          >
            <Download className="h-3.5 w-3.5 text-[#7C83FF]" /> JSON
          </a>
          <a
            href={seyonicApi.getAuditExportUrl('csv')}
            className="inline-flex items-center gap-1.5 rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-1.5 font-mono text-xs text-[#F8FAFC] hover:border-[#7C83FF]"
          >
            <Download className="h-3.5 w-3.5 text-[#7C83FF]" /> CSV
          </a>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[#94A3B8]" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadLogs()}
            placeholder="Search actor, action, incident ID..."
            className="w-full rounded border border-[#1E2D44] bg-[#111B2B] py-2 pl-8 pr-3 text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-2 text-xs text-[#F8FAFC]"
        >
          <option value="">All Statuses</option>
          <option value="OK">OK</option>
          <option value="FLAGGED_INJECTION">FLAGGED_INJECTION</option>
          <option value="DENIED">DENIED</option>
        </select>
        <button
          onClick={loadLogs}
          className="rounded bg-[#7C83FF] px-4 py-2 text-xs font-medium text-[#F8FAFC]"
        >
          Filter
        </button>
      </div>

      {error && <ErrorState message={error} />}
      {loading ? (
        <LoadingState label="Loading audit trail..." />
      ) : logs.length === 0 ? (
        <EmptyState title="No audit logs found" />
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#1E2D44] bg-[#111B2B]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1E2D44] bg-[#0D1422] text-[#94A3B8]">
              <tr>
                <th className="px-4 py-2.5 font-medium">Time</th>
                <th className="px-4 py-2.5 font-medium">Actor</th>
                <th className="px-4 py-2.5 font-medium">Action</th>
                <th className="px-4 py-2.5 font-medium">Incident</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Event Hash</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2D44]">
              {logs.map((row) => (
                <tr key={row.id} className="hover:bg-[#172337]/60">
                  <td className="px-4 py-2.5 font-mono text-[11px] text-[#94A3B8]">{row.created_at}</td>
                  <td className="px-4 py-2.5 font-mono text-[#F8FAFC]">
                    {row.actor} <span className="text-[#94A3B8]">({row.actor_role})</span>
                  </td>
                  <td className="px-4 py-2.5 font-mono text-[#7C83FF]">{row.action}</td>
                  <td className="px-4 py-2.5 font-mono text-[#94A3B8]">{row.incident_id || '—'}</td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={row.status === 'OK' ? 'HEALTHY' : row.status === 'DENIED' ? 'CRITICAL' : 'WARNING'} />
                  </td>
                  <td className="px-4 py-2.5 font-mono text-[11px] text-[#94A3B8]" title={row.event_hash}>
                    {row.event_hash.slice(0, 16)}…
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
