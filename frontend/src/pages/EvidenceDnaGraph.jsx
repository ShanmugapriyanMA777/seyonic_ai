import React, { useEffect, useMemo, useState } from 'react';
import { Background, Controls, ReactFlow } from '@xyflow/react';
import { seyonicApi } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { EvidenceDrawer } from '../components/EvidenceDrawer';

export function EvidenceDnaGraph({ incidentId }) {
  const [evidence, setEvidence] = useState([]);
  const [hypotheses, setHypotheses] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [deps, setDeps] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!incidentId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([
      seyonicApi.getEvidence(incidentId),
      seyonicApi.getHypotheses(incidentId),
      seyonicApi.getTimeline(incidentId),
      seyonicApi.getDependencies(incidentId),
    ])
      .then(([evd, hyp, tml, dep]) => {
        setEvidence(evd);
        setHypotheses(hyp);
        setTimeline(tml);
        setDeps(dep);
      })
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, [incidentId]);

  const { nodes, edges } = useMemo(() => {
    const rfNodes = [];
    const rfEdges = [];

    hypotheses.forEach((h, i) => {
      rfNodes.push({
        id: h.id,
        position: { x: 20, y: i * 115 + 20 },
        data: {
          label: (
            <div className="text-left">
              <div className="font-mono text-[10px] text-[#7C83FF]">HYPOTHESIS · {h.status}</div>
              <div className="mt-0.5 text-xs font-medium text-[#F8FAFC]">{h.title}</div>
            </div>
          ),
        },
        style: {
          width: 240,
          background: '#111B2B',
          border: `1.5px solid ${h.status === 'SUPPORTED' ? '#22C55E' : h.status === 'CONTRADICTED' ? '#EF4444' : '#FACC15'}`,
          borderRadius: 8,
          padding: 8,
        },
      });
    });

    evidence.forEach((e, i) => {
      rfNodes.push({
        id: e.id,
        position: { x: 340, y: i * 95 + 20 },
        data: {
          label: (
            <div className="text-left">
              <div className="font-mono text-[10px] text-[#38BDF8]">{e.id}</div>
              <div className="text-xs font-semibold text-[#F8FAFC]">{e.source}</div>
              <div className="text-[10px] text-[#94A3B8]">{e.method}</div>
            </div>
          ),
        },
        style: {
          width: 210,
          background: '#0D1422',
          border: `1.5px solid ${e.injection_detected ? '#EF4444' : '#38BDF8'}`,
          borderRadius: 8,
          padding: 8,
        },
      });
    });

    const components = Array.from(
      new Set([
        ...deps.map((d) => d.source_node),
        ...deps.map((d) => d.target_node),
        ...timeline.map((t) => t.component),
      ])
    ).slice(0, 8);

    components.forEach((comp, i) => {
      rfNodes.push({
        id: `COMP-${comp}`,
        position: { x: 640, y: i * 95 + 20 },
        data: {
          label: (
            <div className="text-left">
              <div className="font-mono text-[10px] text-[#94A3B8]">COMPONENT</div>
              <div className="font-mono text-xs font-semibold text-[#F8FAFC]">{comp}</div>
            </div>
          ),
        },
        style: {
          width: 200,
          background: '#172337',
          border: '1px solid #1E2D44',
          borderRadius: 8,
          padding: 8,
        },
      });
    });

    hypotheses.forEach((h) => {
      (h.supporting_evidence_ids || []).forEach((eid) => {
        rfEdges.push({
          id: `sup-${h.id}-${eid}`,
          source: eid,
          target: h.id,
          label: 'supports',
          style: { stroke: '#22C55E' },
          labelStyle: { fill: '#22C55E', fontSize: 10 },
        });
      });
      (h.refuting_evidence_ids || []).forEach((eid) => {
        rfEdges.push({
          id: `ref-${h.id}-${eid}`,
          source: eid,
          target: h.id,
          label: 'contradicts',
          style: { stroke: '#EF4444' },
          labelStyle: { fill: '#EF4444', fontSize: 10 },
        });
      });
    });

    evidence.forEach((e) => {
      const comp = e.metadata_json?.component;
      if (comp && components.includes(comp)) {
        rfEdges.push({
          id: `cor-${e.id}-${comp}`,
          source: e.id,
          target: `COMP-${comp}`,
          label: 'correlates',
          style: { stroke: '#38BDF8' },
          labelStyle: { fill: '#38BDF8', fontSize: 10 },
        });
      }
    });

    for (let i = 0; i < timeline.length - 1; i++) {
      const a = timeline[i].evidence_id;
      const b = timeline[i + 1].evidence_id;
      if (a && b && a !== b) {
        rfEdges.push({
          id: `pre-${a}-${b}-${i}`,
          source: a,
          target: b,
          label: 'precedes',
          style: { stroke: '#FACC15', strokeDasharray: '4 3' },
          labelStyle: { fill: '#FACC15', fontSize: 10 },
        });
      }
    }

    deps.forEach((d, idx) => {
      if (components.includes(d.source_node) && components.includes(d.target_node)) {
        rfEdges.push({
          id: `dep-${idx}`,
          source: `COMP-${d.source_node}`,
          target: `COMP-${d.target_node}`,
          label: 'depends-on',
          style: { stroke: '#7C83FF' },
          labelStyle: { fill: '#7C83FF', fontSize: 10 },
        });
      }
    });

    return { nodes: rfNodes, edges: rfEdges };
  }, [evidence, hypotheses, timeline, deps]);

  if (!incidentId) return <EmptyState title="Select an incident" />;
  if (loading) return <LoadingState label="Building Evidence DNA Graph..." />;
  if (error) return <ErrorState message={error} />;
  if (evidence.length === 0) return <EmptyState title="No retrieved evidence yet" />;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-[#F8FAFC]">Evidence DNA Graph</h1>
        <p className="mt-0.5 text-xs text-[#94A3B8]">
          Supports, contradicts, correlates, precedes, and depends-on links. Click an evidence node to inspect.
        </p>
      </div>
      <div className="h-[520px] rounded-lg border border-[#1E2D44] bg-[#0D1422]">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodeClick={(_e, node) => {
            const match = evidence.find((ev) => ev.id === node.id);
            if (match) setSelectedEvidence(match);
          }}
          fitView
        >
          <Background color="#1E2D44" gap={20} />
          <Controls />
        </ReactFlow>
      </div>
      <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} />
    </div>
  );
}
