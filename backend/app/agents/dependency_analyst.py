"""Agent 6: Dependency Analyst — NetworkX upstream/downstream propagation analysis."""

import time
from typing import Any
import networkx as nx
from app.agents.state import InvestigationState


def run_dependency_analyst(state: InvestigationState) -> dict[str, Any]:
    start = time.perf_counter()
    raw_edges = state.get("dependency_edges", [])
    evidence_items = state.get("evidence_items", [])
    sig = state.get("normalized_signal", {})
    failing_component = sig.get("component", "unknown-component")

    graph = nx.DiGraph()
    for edge in raw_edges:
        src = str(edge.get("source") or edge.get("source_node"))
        tgt = str(edge.get("target") or edge.get("target_node"))
        etype = str(edge.get("edge_type", "FLOWS_TO"))
        graph.add_edge(src, tgt, edge_type=etype)

    if failing_component not in graph:
        graph.add_node(failing_component)

    ancestors = nx.ancestors(graph, failing_component)
    descendants = nx.descendants(graph, failing_component)

    # Classify each node solely from retrieved evidence content
    node_states: dict[str, str] = {}
    suspected_origins: list[str] = []

    for node in graph.nodes:
        direct_evidence = [e for e in evidence_items if e.get("component") == node]
        mention_evidence = [
            e
            for e in evidence_items
            if e.get("component") == node or node.lower() in str(e.get("content", "")).lower()
        ]
        if not mention_evidence:
            node_states[node] = "IMPACTED" if node == failing_component else "UNKNOWN"
            continue

        joined = " ".join(e.get("content", "").lower() for e in mention_evidence)
        direct_joined = " ".join(e.get("content", "").lower() for e in direct_evidence)
        has_healthy = any(w in joined for w in ("healthy", "error_rate=0.0%", "unchanged since", "nominal"))
        has_change_or_fault = any(
            w in joined
            for w in (
                "renamed",
                "commit",
                "expired",
                "429",
                "401",
                "refused",
                "exhausted",
                "oomkilled",
                "packet loss",
                "etimedout",
                "null",
                "duplicate",
                "0 rows",
                "nosuchkey",
                "zerodivision",
                "diff",
            )
        )

        if has_healthy and not has_change_or_fault:
            node_states[node] = "HEALTHY"
        elif node in ancestors and (has_change_or_fault or direct_evidence):
            # Upstream origin: CONFIRMED only when direct evidence exists for that upstream node
            is_direct_diff = bool(direct_evidence) and any(
                w in direct_joined for w in ("commit", "diff", "renamed", "published", "expired", "exhausted", "429", "refused", "packet loss", "0 rows", "null", "duplicate")
            )
            node_states[node] = "CONFIRMED" if is_direct_diff else "SUSPECTED_ORIGIN"
            suspected_origins.append(node)
        elif node == failing_component:
            node_states[node] = "CONFIRMED" if has_change_or_fault and not ancestors else "IMPACTED"
            if has_change_or_fault and not ancestors:
                suspected_origins.append(node)
        elif node in descendants or any(w in joined for w in ("sla breached", "degraded", "failed")):
            node_states[node] = "IMPACTED"
        else:
            node_states[node] = "UNKNOWN"

    enriched_edges: list[dict[str, Any]] = []
    for u, v, data in graph.edges(data=True):
        enriched_edges.append(
            {
                "source_node": u,
                "target_node": v,
                "edge_type": data.get("edge_type", "FLOWS_TO"),
                "source_status": node_states.get(u, "UNKNOWN"),
                "target_status": node_states.get(v, "UNKNOWN"),
                "metadata_json": {
                    "on_upstream_path": (u in ancestors or u == failing_component) and (v in ancestors or v == failing_component),
                    "downstream_blast_radius": v in descendants,
                },
            }
        )

    duration_ms = max(1, int((time.perf_counter() - start) * 1000))
    runs = list(state.get("agent_runs", []))
    runs.append(
        {
            "agent_name": "dependency_analyst",
            "agent_order": 6,
            "attempt": int(state.get("investigation_pass", 1)),
            "status": "COMPLETED",
            "duration_ms": duration_ms,
            "input_summary": f"Failing component={failing_component}, edges={len(enriched_edges)}",
            "output_summary": (
                f"NetworkX nodes={graph.number_of_nodes()}, upstream={len(ancestors)}, "
                f"downstream={len(descendants)}, suspected_origins={suspected_origins or ['NONE']}"
            ),
        }
    )

    return {
        "dependency_edges": enriched_edges,
        "dependency_node_states": node_states,
        "suspected_origin_nodes": suspected_origins,
        "graph_metrics": {
            "node_count": graph.number_of_nodes(),
            "edge_count": graph.number_of_edges(),
            "upstream_ancestors": sorted(ancestors),
            "downstream_descendants": sorted(descendants),
        },
        "agent_runs": runs,
    }
