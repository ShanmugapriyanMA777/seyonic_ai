import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  Clock,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

const SEVERITY_COLORS = {
  CRITICAL: '#EF4444',
  HIGH: '#F97316',
  MEDIUM: '#FACC15',
  LOW: '#38BDF8',
  UNKNOWN: '#64748B',
};

export function CommandCenter({ onSelectIncident, refreshTrigger }) {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [agentStatus, setAgentStatus] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [runningDemo, setRunningDemo] = useState(false);
  const [error, setError] = useState('');

  const loadData = async () => {
    try {
      setError('');
      const [statsRes, incRes, agentRes, healthRes] = await Promise.all([
        seyonicApi.getStats(),
        seyonicApi.listIncidents(),
        seyonicApi.getAgentsStatus(),
        seyonicApi.getHealth(),
      ]);
      setStats(statsRes);
      setIncidents(incRes);
      setAgentStatus(agentRes);
      setHealth(healthRes);
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Failed to load command center');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    const timer = setInterval(() => {
      seyonicApi.getAgentsStatus().then(setAgentStatus).catch(() => {});
    }, 5000);
    return () => clearInterval(timer);
  }, [refreshTrigger]);

  const handleRunPrimaryDemo = async () => {
    setRunningDemo(true);
    setError('');
    try {
      const res = await seyonicApi.runScenario('SCN-SCHEMA-DRIFT-01');
      if (res?.incident?.id) {
        onSelectIncident(res.incident.id);
      }
      await loadData();
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Failed to run primary demo');
    } finally {
      setRunningDemo(false);
    }
  };

  if (loading) return <LoadingState label="Loading Seyonic Command Center..." />;

  const summary = stats?.summary || {};
  const bySeverity = stats?.charts?.by_severity || [];
  const byDomain = stats?.charts?.by_domain || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[#F8FAFC]">Command Center</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            Autonomous incident intelligence overview — strictly read-only evidence & advisory approvals.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={loadData}
            className="inline-flex items-center gap-1.5 rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-2 text-xs font-medium text-[#F8FAFC] hover:bg-[#172337]"
          >
            <RefreshCw className="h-3.5 w-3.5 text-[#94A3B8]" />
            <span>Refresh</span>
          </button>
          <button
            onClick={handleRunPrimaryDemo}
            disabled={runningDemo}
            className="inline-flex items-center gap-1.5 rounded bg-[#7C83FF] px-3.5 py-2 text-xs font-medium text-[#F8FAFC] hover:bg-[#7C83FF]/90 disabled:opacity-60"
          >
            <Play className="h-3.5 w-3.5" />
            <span>{runningDemo ? 'Investigating Schema Drift...' : 'Run Primary Demo'}</span>
          </button>
        </div>
      </div>

      {error && <ErrorState message={error} onRetry={loadData} />}

      {/* KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Investigated Incidents"
          value={summary.investigated_count ?? 0}
          sub={`${summary.total_incidents ?? 0} total recorded`}
          icon={CheckCircle2}
          accent="text-[#22C55E]"
        />
        <KpiCard
          label="Active Investigations"
          value={summary.active_count ?? 0}
          sub="Open or currently running"
          icon={Activity}
          accent="text-[#38BDF8]"
        />
        <KpiCard
          label="Pending Human Approval"
          value={summary.pending_approval_count ?? 0}
          sub="Advisory only · no auto-exec"
          icon={Clock}
          accent="text-[#7C83FF]"
        />
        <KpiCard
          label="False Positives Filtered"
          value={summary.false_positive_count ?? 0}
          sub={`${summary.inconclusive_count ?? 0} inconclusive / more evidence`}
          icon={AlertOctagon}
          accent="text-[#FACC15]"
        />
      </div>

      {/* Charts + System Health + Live Agent Activity */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-4">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Incidents by Severity</h2>
          <p className="text-xs text-[#94A3B8]">Measured counts from database</p>
          <div className="mt-3 h-48">
            {bySeverity.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-[#94A3B8]">
                No incidents recorded yet
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bySeverity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2D44" />
                  <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1422',
                      borderColor: '#1E2D44',
                      color: '#F8FAFC',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {bySeverity.map((entry) => (
                      <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name] || '#7C83FF'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-4">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Failure Domains</h2>
          <p className="text-xs text-[#94A3B8]">Classified by Incident Detector</p>
          <div className="mt-3 h-48">
            {byDomain.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-[#94A3B8]">
                No domain breakdown yet
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byDomain} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2D44" />
                  <XAxis type="number" stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                  <YAxis dataKey="name" type="category" width={115} stroke="#94A3B8" fontSize={10} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1422',
                      borderColor: '#1E2D44',
                      color: '#F8FAFC',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="value" fill="#7C83FF" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#F8FAFC]">System Health & Safety</h2>
            <StatusBadge value={health?.status === 'healthy' ? 'HEALTHY' : 'WARNING'} />
          </div>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2">
              <span className="text-[#94A3B8]">Database Backend</span>
              <span className="font-mono text-[#F8FAFC]">
                {health?.database?.backend || 'Unknown'}
              </span>
            </div>
            <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2">
              <span className="text-[#94A3B8]">Execution Guard</span>
              <span className="font-mono text-[#22C55E]">execution_permitted = false</span>
            </div>
            <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2">
              <span className="text-[#94A3B8]">Telemetry Mode</span>
              <span className="font-mono text-[#FACC15]">SYNTHETIC_DEMO</span>
            </div>
          </div>

          <div className="pt-1">
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="font-medium text-[#F8FAFC]">Latest 10-Agent Pipeline</span>
              <span className="font-mono text-[11px] text-[#94A3B8]">
                {agentStatus?.incident_id || 'IDLE'}
              </span>
            </div>
            <div className="grid grid-cols-5 gap-1.5">
              {(agentStatus?.stages || []).map((st) => (
                <div
                  key={st.agent_name}
                  title={`${st.order}. ${st.label}: ${st.status}`}
                  className="rounded border border-[#1E2D44] bg-[#0D1422] p-1.5 text-center"
                >
                  <div className="font-mono text-[10px] text-[#94A3B8]">A{st.order}</div>
                  <div
                    className={`mt-0.5 text-[10px] font-medium ${
                      st.status === 'COMPLETED'
                        ? 'text-[#22C55E]'
                        : st.status === 'SKIPPED'
                        ? 'text-[#FACC15]'
                        : 'text-[#64748B]'
                    }`}
                  >
                    {st.status === 'COMPLETED' ? 'OK' : st.status === 'SKIPPED' ? 'SKIP' : 'IDLE'}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Incidents Table */}
      <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B]">
        <div className="flex items-center justify-between border-b border-[#1E2D44] px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold text-[#F8FAFC]">Incident Queue</h2>
            <p className="text-xs text-[#94A3B8]">Click any incident to open its workspace, RCA, and approval package</p>
          </div>
          <button
            onClick={() => navigate('/intake')}
            className="inline-flex items-center gap-1.5 rounded border border-[#1E2D44] bg-[#172337] px-3 py-1.5 text-xs text-[#F8FAFC] hover:border-[#7C83FF]"
          >
            <Sparkles className="h-3.5 w-3.5 text-[#7C83FF]" />
            <span>New Intake</span>
          </button>
        </div>
        {incidents.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="No incidents investigated yet"
              description="Run the primary upstream schema-drift demo or submit a custom signal in Incident Intake."
              action={
                <button
                  onClick={handleRunPrimaryDemo}
                  className="rounded bg-[#7C83FF] px-4 py-2 text-xs font-medium text-[#F8FAFC]"
                >
                  Run Primary Schema Demo
                </button>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#1E2D44] bg-[#0D1422] text-[#94A3B8]">
                <tr>
                  <th className="px-4 py-2.5 font-medium">ID</th>
                  <th className="px-4 py-2.5 font-medium">Title</th>
                  <th className="px-4 py-2.5 font-medium">Component</th>
                  <th className="px-4 py-2.5 font-medium">Domain</th>
                  <th className="px-4 py-2.5 font-medium">Severity</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium">Confidence</th>
                  <th className="px-4 py-2.5 font-medium">Origin</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2D44]">
                {incidents.map((inc) => (
                  <tr
                    key={inc.id}
                    onClick={() => {
                      onSelectIncident(inc.id);
                      navigate('/workspace');
                    }}
                    className="cursor-pointer transition-colors hover:bg-[#172337]"
                  >
                    <td className="px-4 py-3 font-mono text-[#7C83FF]">{inc.id}</td>
                    <td className="px-4 py-3 font-medium text-[#F8FAFC]">{inc.title}</td>
                    <td className="px-4 py-3 font-mono text-[#94A3B8]">{inc.component}</td>
                    <td className="px-4 py-3 font-mono text-[#94A3B8]">{inc.failure_domain}</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={inc.severity} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={inc.status} />
                    </td>
                    <td className="px-4 py-3 font-mono text-[#F8FAFC]">
                      {inc.confidence_score !== null && inc.confidence_score !== undefined
                        ? `${Math.round(inc.confidence_score * 100)}%`
                        : '—'}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#FACC15]">
                        <ShieldCheck className="h-3.5 w-3.5" />
                        {inc.is_synthetic ? 'SYNTHETIC' : 'EXTERNAL'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function KpiCard({ label, value, sub, icon: Icon, accent }) {
  return (
    <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-[#94A3B8]">{label}</span>
        <Icon className={`h-4 w-4 ${accent}`} />
      </div>
      <div className="mt-2 font-mono text-2xl font-semibold text-[#F8FAFC]">{value}</div>
      <div className="mt-1 text-[11px] text-[#94A3B8]">{sub}</div>
    </div>
  );
}
