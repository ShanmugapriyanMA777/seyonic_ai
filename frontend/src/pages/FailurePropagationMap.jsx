import React, { useEffect, useMemo, useState } from 'react';
import { Background, Controls, ReactFlow } from '@xyflow/react';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

const NODE_COLORS = {
  HEALTHY: '#22C55E',
  SUSPECTED_ORIGIN: '#F97316',
  CONFIRMED: '#EF4444',
  IMPACTED: '#FACC15',
  UNKNOWN: '#64748B',
};

export function FailurePropagationMap({ incidentId }) {
  const [deps, setDeps] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!incidentId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    seyonicApi
      .getDependencies(incidentId)
      .then(setDeps)
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  const { nodes, edges, nodeStates } = useMemo(() => {
    const states = {};
    deps.forEach((d) => {
      states[d.source_node] = d.source_status;
      states[d.target_node] = d.target_status;
    });

    const nodeNames = Object.keys(states);
    const rfNodes = nodeNames.map((name, idx) => {
      const st = states[name] || 'UNKNOWN';
      const color = NODE_COLORS[st] || NODE_COLORS.UNKNOWN;
      return {
        id: name,
        position: { x: (idx % 3) * 290 + 40, y: Math.floor(idx / 3) * 150 + 40 },
        data: {
          label: (
            <div className="text-left space-y-1">
              <div className="font-mono text-xs font-semibold text-[#F8FAFC]">{name}</div>
              <StatusBadge value={st} />
            </div>
          ),
        },
        style: {
          width: 230,
          background: '#111B2B',
          border: `2px solid ${color}`,
          borderRadius: 8,
          padding: 10,
        },
      };
    });

    const rfEdges = deps.map((d) => ({
      id: d.id,
      source: d.source_node,
      target: d.target_node,
      label: d.edge_type,
      animated: d.source_status === 'CONFIRMED' || d.source_status === 'SUSPECTED_ORIGIN',
      style: { stroke: NODE_COLORS[d.source_status] || '#7C83FF', strokeWidth: 2 },
      labelStyle: { fill: '#94A3B8', fontSize: 10 },
    }));

    return { nodes: rfNodes, edges: rfEdges, nodeStates: states };
  }, [deps]);

  if (!incidentId) return <EmptyState title="Select an incident" />;
  if (loading) return <LoadingState label="Computing NetworkX propagation graph..." />;
  if (error) return <ErrorState message={error} />;
  if (deps.length === 0) return <EmptyState title="No dependency topology recorded" />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-[#F8FAFC]">Failure Propagation Map</h1>
          <p className="mt-0.5 text-xs text-[#94A3B8]">
            NetworkX upstream/downstream dependency graph classifying healthy, suspected origin, confirmed, and unknown nodes.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {Object.keys(NODE_COLORS).map((status) => (
            <StatusBadge key={status} value={status} />
          ))}
        </div>
      </div>

      <div className="h-[460px] rounded-lg border border-[#1E2D44] bg-[#0D1422]">
        <ReactFlow nodes={nodes} edges={edges} fitView>
          <Background color="#1E2D44" gap={20} />
          <Controls />
        </ReactFlow>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {Object.entries(nodeStates).map(([node, st]) => (
          <div key={node} className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-3">
            <div className="font-mono text-xs font-medium text-[#F8FAFC]">{node}</div>
            <div className="mt-1.5">
              <StatusBadge value={st} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
