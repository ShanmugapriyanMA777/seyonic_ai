"""LangGraph 10-agent state machine with conditional false-positive, retry, and inconclusive routing."""

from langgraph.graph import END, StateGraph
from app.agents.approval_package_generator import run_approval_package_generator
from app.agents.dependency_analyst import run_dependency_analyst
from app.agents.evidence_investigator import run_evidence_investigator
from app.agents.evidence_validator import run_evidence_validator
from app.agents.hypothesis_generator import run_hypothesis_generator
from app.agents.incident_detector import run_incident_detector
from app.agents.remediation_advisor import run_remediation_advisor
from app.agents.root_cause_intelligence import run_root_cause_intelligence
from app.agents.signal_observer import run_signal_observer
from app.agents.state import InvestigationState
from app.agents.timeline_reconstructor import run_timeline_reconstructor


def _route_after_detector(state: InvestigationState) -> str:
    if state.get("is_false_positive"):
        return "end_false_positive"
    return "hypothesis_generator"


def _route_after_validator(state: InvestigationState) -> str:
    decision = state.get("validation_decision", "INCONCLUSIVE")
    if decision == "RETRY_EVIDENCE":
        return "evidence_investigator"
    if decision == "VALIDATED":
        return "remediation_advisor"
    return "approval_package_generator"


def build_investigation_graph():
    builder = StateGraph(InvestigationState)

    builder.add_node("signal_observer", run_signal_observer)
    builder.add_node("incident_detector", run_incident_detector)
    builder.add_node("hypothesis_generator", run_hypothesis_generator)
    builder.add_node("evidence_investigator", run_evidence_investigator)
    builder.add_node("timeline_reconstructor", run_timeline_reconstructor)
    builder.add_node("dependency_analyst", run_dependency_analyst)
    builder.add_node("root_cause_intelligence", run_root_cause_intelligence)
    builder.add_node("evidence_validator", run_evidence_validator)
    builder.add_node("remediation_advisor", run_remediation_advisor)
    builder.add_node("approval_package_generator", run_approval_package_generator)

    builder.set_entry_point("signal_observer")
    builder.add_edge("signal_observer", "incident_detector")
    builder.add_conditional_edges(
        "incident_detector",
        _route_after_detector,
        {
            "end_false_positive": END,
            "hypothesis_generator": "hypothesis_generator",
        },
    )
    builder.add_edge("hypothesis_generator", "evidence_investigator")
    builder.add_edge("evidence_investigator", "timeline_reconstructor")
    builder.add_edge("timeline_reconstructor", "dependency_analyst")
    builder.add_edge("dependency_analyst", "root_cause_intelligence")
    builder.add_edge("root_cause_intelligence", "evidence_validator")
    builder.add_conditional_edges(
        "evidence_validator",
        _route_after_validator,
        {
            "evidence_investigator": "evidence_investigator",
            "remediation_advisor": "remediation_advisor",
            "approval_package_generator": "approval_package_generator",
        },
    )
    builder.add_edge("remediation_advisor", "approval_package_generator")
    builder.add_edge("approval_package_generator", END)

    return builder.compile()


INVESTIGATION_GRAPH = build_investigation_graph()
