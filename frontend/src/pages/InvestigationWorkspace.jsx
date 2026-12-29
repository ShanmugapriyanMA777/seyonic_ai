import React, { useEffect, useMemo, useState } from 'react';
import { Background, Controls, MiniMap, ReactFlow } from '@xyflow/react';
import { Play, RefreshCw } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

const STATUS_BORDER = {
  COMPLETED: '#22C55E',
  LOOPED: '#FACC15',
  RUNNING: '#38BDF8',
  SKIPPED: '#FACC15',
  FAILED: '#EF4444',
  IDLE: '#334155',
};

export function InvestigationWorkspace({ incidentId, onRefresh }) {
  const [agentStatus, setAgentStatus] = useState(null);
  const [selectedStage, setSelectedStage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [rerunning, setRerunning] = useState(false);
  const [error, setError] = useState('');

  const loadStatus = async () => {
    try {
      setError('');
      const data = await seyonicApi.getAgentsStatus(incidentId);
      setAgentStatus(data);
    } catch (e) {
      setError(e?.response?.data?.detail || e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStatus();
    const t = setInterval(loadStatus, 4000);
    return () => clearInterval(t);
  }, [incidentId]);

  const handleRerun = async () => {
    if (!incidentId) return;
    setRerunning(true);
    try {
      await seyonicApi.investigateIncident(incidentId);
      await loadStatus();
      if (onRefresh) onRefresh();
    } catch (e) {
      setError(e?.response?.data?.detail || e.message);
    } finally {
      setRerunning(false);
    }
  };

  const { nodes, edges } = useMemo(() => {
    const stages = agentStatus?.stages || [];
    const rfNodes = stages.map((st, idx) => {
      const col = idx % 5;
      const row = Math.floor(idx / 5);
      const border = STATUS_BORDER[st.status] || STATUS_BORDER.IDLE;
      return {
        id: st.agent_name,
        position: { x: col * 235 + 20, y: row * 175 + 25 },
        data: {
          label: (
            <div className="text-left">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] text-[#7C83FF]">AGENT {st.order}</span>
                <span className="font-mono text-[10px] text-[#94A3B8]">
                  {st.duration_ms ? `${st.duration_ms}ms` : '—'}
                </span>
              </div>
              <div className="mt-0.5 text-xs font-semibold text-[#F8FAFC]">{st.label}</div>
              <div className="mt-1 font-mono text-[10px] text-[#94A3B8]">
                {st.status} {st.attempt > 1 ? `(pass ${st.attempt})` : ''}
              </div>
            </div>
          ),
        },
        style: {
          width: 205,
          background: '#111B2B',
          color: '#F8FAFC',
          border: `1.5px solid ${border}`,
          borderRadius: 8,
          padding: 10,
        },
      };
    });

    const rfEdges = [];
    for (let i = 0; i < stages.length - 1; i++) {
      rfEdges.push({
        id: `e-${stages[i].agent_name}-${stages[i + 1].agent_name}`,
        source: stages[i].agent_name,
        target: stages[i + 1].agent_name,
        animated: stages[i + 1].status === 'RUNNING',
        style: { stroke: '#7C83FF', strokeWidth: 1.5 },
      });
    }
    if (stages.length >= 8) {
      rfEdges.push({
        id: 'retry-8-to-4',
        source: 'evidence_validator',
        target: 'evidence_investigator',
        label: 'retry <= 2',
        style: { stroke: '#FACC15', strokeDasharray: '5 4' },
        labelStyle: { fill: '#FACC15', fontSize: 10 },
      });
    }
    return { nodes: rfNodes, edges: rfEdges };
  }, [agentStatus]);

  if (loading) return <LoadingState label="Loading 10-agent LangGraph workspace..." />;
  if (!agentStatus?.stages?.length) return <EmptyState title="No active agent pipeline" />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-[#F8FAFC]">Investigation Workspace</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            Live 10-agent LangGraph state workflow · Active Incident:{' '}
            <span className="font-mono text-[#7C83FF]">{agentStatus.incident_id || 'NONE'}</span>
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <StatusBadge value={agentStatus.incident_status} />
          <button
            onClick={loadStatus}
            className="inline-flex items-center gap-1.5 rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-1.5 text-xs text-[#F8FAFC] hover:bg-[#172337]"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Poll
          </button>
          {incidentId && (
            <button
              onClick={handleRerun}
              disabled={rerunning}
              className="inline-flex items-center gap-1.5 rounded bg-[#7C83FF] px-3 py-1.5 text-xs font-medium text-[#F8FAFC] hover:bg-[#7C83FF]/90 disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5" /> {rerunning ? 'Running...' : 'Re-Run Pipeline'}
            </button>
          )}
        </div>
      </div>

      {error && <ErrorState message={error} />}

      <div className="h-[410px] rounded-lg border border-[#1E2D44] bg-[#0D1422]">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodeClick={(_e, node) => {
            const st = agentStatus.stages.find((s) => s.agent_name === node.id);
            setSelectedStage(st || null);
          }}
          fitView
        >
          <Background color="#1E2D44" gap={20} />
          <Controls />
          <MiniMap nodeColor="#172337" maskColor="rgba(8, 13, 24, 0.75)" />
        </ReactFlow>
      </div>

      {selectedStage && (
        <div className="rounded-lg border border-[#7C83FF]/40 bg-[#111B2B] p-4 text-xs">
          <div className="flex items-center justify-between">
            <div className="font-semibold text-[#F8FAFC]">
              Agent {selectedStage.order}: {selectedStage.label}
            </div>
            <StatusBadge value={selectedStage.status} />
          </div>
          <p className="mt-1 text-[#94A3B8]">{selectedStage.role}</p>
          <div className="mt-2 rounded border border-[#1E2D44] bg-[#0D1422] p-3 font-mono text-[11px] text-[#F8FAFC]">
            {selectedStage.output_summary || 'No output recorded yet.'}
          </div>
        </div>
      )}
    </div>
  );
}
