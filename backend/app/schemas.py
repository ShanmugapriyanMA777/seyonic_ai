"""Pydantic v2 request and response schemas with mandatory safety invariants."""

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_APPROVAL_STATES = (
    "PENDING_HUMAN_APPROVAL",
    "APPROVED",
    "REJECTED",
    "MORE_EVIDENCE_REQUIRED",
)
ALLOWED_DECISIONS = ("APPROVED", "REJECTED", "MORE_EVIDENCE_REQUIRED")
ALLOWED_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=4, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    full_name: str
    role: str
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SignalCreate(BaseModel):
    source: str = Field(..., min_length=2, max_length=120)
    signal_time: datetime | None = None
    component: str = Field(..., min_length=2, max_length=160)
    signal_type: str = Field(default="pipeline_alert", max_length=80)
    severity_hint: str = Field(default="HIGH")
    summary: str = Field(..., min_length=3)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    environment: str = Field(default="synthetic-demo", max_length=64)
    is_synthetic: bool = True
    scenario_id: str | None = None
    auto_create_incident: bool = True
    auto_investigate: bool = False


class SignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str | None
    source: str
    signal_time: datetime
    component: str
    signal_type: str
    severity_hint: str
    summary: str
    raw_payload: dict[str, Any]
    normalized_payload: dict[str, Any]
    is_synthetic: bool
    injection_detected: bool
    created_at: datetime


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(default="")
    severity: str = Field(default="HIGH")
    component: str = Field(default="unknown-component", max_length=160)
    failure_domain: str = Field(default="UNKNOWN", max_length=80)
    environment: str = Field(default="synthetic-demo", max_length=64)
    scenario_id: str | None = None
    is_synthetic: bool = True
    signal: SignalCreate | None = None
    telemetry_override: dict[str, Any] | None = None
    auto_investigate: bool = False


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    severity: str
    status: str
    failure_domain: str
    component: str
    environment: str
    scenario_id: str | None
    is_synthetic: bool
    execution_permitted: Literal[False] = False
    confidence_score: float | None
    created_at: datetime
    updated_at: datetime


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    source: str
    event_time: datetime
    content: str
    method: str
    content_hash: str
    trust_level: str
    evidence_role: str
    is_synthetic: bool
    injection_detected: bool
    injection_flags: list[str]
    metadata_json: dict[str, Any]
    created_at: datetime


class HypothesisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    title: str
    category: str
    description: str
    supporting_criteria: list[str]
    refuting_criteria: list[str]
    supporting_evidence_ids: list[str]
    refuting_evidence_ids: list[str]
    status: str
    score: float
    rationale: str
    created_at: datetime


class TimelineEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    sequence_order: int
    event_time: datetime
    component: str
    event_type: str
    severity: str
    summary: str
    evidence_id: str | None
    is_earliest_abnormality: bool
    is_synthetic: bool
    created_at: datetime


class DependencyEdgeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    edge_type: str
    source_node: str
    target_node: str
    source_status: str
    target_status: str
    metadata_json: dict[str, Any]
    created_at: datetime


class DiagnosisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    status: str
    root_cause_statement: str
    causal_chain: list[dict[str, Any]]
    rejected_hypotheses: list[dict[str, Any]]
    missing_evidence: list[str]
    cited_evidence_ids: list[str]
    confidence_score: float
    confidence_breakdown: dict[str, Any]
    unresolved_contradictions: int
    is_validated: bool
    validation_notes: str
    created_at: datetime


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    action: str
    rationale: str
    preconditions: list[str]
    impact: dict[str, Any]
    risk: dict[str, Any]
    validation: dict[str, Any]
    success_criteria: list[str]
    rollback: dict[str, Any]
    rollback_triggers: list[str]
    supporting_evidence_ids: list[str]
    execution_permitted: Literal[False] = False
    created_at: datetime


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED", "MORE_EVIDENCE_REQUIRED"]
    comment: str = Field(default="", max_length=2000)
    execution_permitted: bool = False

    @field_validator("execution_permitted")
    @classmethod
    def forbid_execution(cls, value: bool) -> bool:
        if value:
            raise ValueError(
                "execution_permitted cannot be true. Seyonic AI records engineering decisions only and never executes remediation."
            )
        return False


class ApprovalDecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    approval_package_id: str
    incident_id: str
    decision: str
    reviewer_id: str
    reviewer_username: str
    reviewer_role: str
    comment: str
    execution_permitted: Literal[False] = False
    created_at: datetime


class ApprovalPackageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    status: str
    summary: str
    execution_permitted: Literal[False] = False
    disclaimer: str
    package_json: dict[str, Any]
    package_markdown: str
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime
    decisions: list[ApprovalDecisionOut] = Field(default_factory=list)


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    agent_name: str
    agent_order: int
    attempt: int
    status: str
    started_at: datetime
    completed_at: datetime | None
    duration_ms: int
    input_summary: str
    output_summary: str
    error_message: str | None


class ToolCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    agent_run_id: str | None
    agent_name: str
    tool_name: str
    access_mode: str
    status: str
    query_params: dict[str, Any]
    result_summary: str
    duration_ms: int
    created_at: datetime


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str | None
    actor: str
    actor_role: str
    action: str
    resource_type: str
    resource_id: str
    status: str
    details: dict[str, Any]
    event_hash: str
    created_at: datetime


class ScenarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    category: str
    severity_hint: str
    description: str
    is_primary_demo: bool
    is_synthetic: bool
