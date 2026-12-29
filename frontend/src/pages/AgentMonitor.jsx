import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

export function AgentMonitor({ incidentId }) {
  const [runs, setRuns] = useState([]);
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    setLoading(true);
    Promise.all([seyonicApi.getAgentRuns(incidentId), seyonicApi.getToolCalls(incidentId)])
      .then(([r, t]) => {
        setRuns(r);
        setTools(t);
      })
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  if (loading) return <LoadingState label="Loading agent run telemetry..." />;
  if (error) return <ErrorState message={error} />;

  const chartData = runs
    .slice(0, 12)
    .reverse()
    .map((r) => ({
      name: `A${r.agent_order} (${r.attempt})`,
      duration_ms: r.duration_ms,
    }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-[#F8FAFC]">Agent Monitor</h1>
        <p className="mt-0.5 text-xs text-[#94A3B8]">
          Execution durations, retry attempts, and strictly READ_ONLY tool call log.
        </p>
      </div>

      {runs.length === 0 ? (
        <EmptyState title="No agent runs recorded" />
      ) : (
        <>
          <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-4">
            <h2 className="text-sm font-semibold text-[#F8FAFC]">Stage Duration (ms)</h2>
            <div className="mt-3 h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2D44" />
                  <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1422',
                      borderColor: '#1E2D44',
                      color: '#F8FAFC',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="duration_ms" fill="#7C83FF" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="overflow-x-auto rounded-lg border border-[#1E2D44] bg-[#111B2B]">
            <div className="border-b border-[#1E2D44] px-4 py-3 text-sm font-semibold text-[#F8FAFC]">
              Agent Execution History ({runs.length})
            </div>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#1E2D44] bg-[#0D1422] text-[#94A3B8]">
                <tr>
                  <th className="px-4 py-2 font-medium">Agent</th>
                  <th className="px-4 py-2 font-medium">Incident</th>
                  <th className="px-4 py-2 font-medium">Attempt</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">Duration</th>
                  <th className="px-4 py-2 font-medium">Output Summary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2D44]">
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-2.5 font-mono text-[#7C83FF]">
                      {r.agent_order}. {r.agent_name}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[#94A3B8]">{r.incident_id}</td>
                    <td className="px-4 py-2.5 font-mono text-[#F8FAFC]">{r.attempt}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge value={r.status} />
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[#F8FAFC]">{r.duration_ms}ms</td>
                    <td className="px-4 py-2.5 text-[#94A3B8]">{r.output_summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="overflow-x-auto rounded-lg border border-[#1E2D44] bg-[#111B2B]">
            <div className="border-b border-[#1E2D44] px-4 py-3 text-sm font-semibold text-[#F8FAFC]">
              Read-Only Tool Calls ({tools.length})
            </div>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#1E2D44] bg-[#0D1422] text-[#94A3B8]">
                <tr>
                  <th className="px-4 py-2 font-medium">Tool</th>
                  <th className="px-4 py-2 font-medium">Access Mode</th>
                  <th className="px-4 py-2 font-medium">Agent</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">Result</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2D44]">
                {tools.map((t) => (
                  <tr key={t.id}>
                    <td className="px-4 py-2.5 font-mono text-[#38BDF8]">{t.tool_name}</td>
                    <td className="px-4 py-2.5 font-mono text-[#22C55E]">{t.access_mode}</td>
                    <td className="px-4 py-2.5 font-mono text-[#94A3B8]">{t.agent_name}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge value={t.status === 'SUCCESS' ? 'HEALTHY' : 'CRITICAL'} />
                    </td>
                    <td className="px-4 py-2.5 text-[#F8FAFC]">{t.result_summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
