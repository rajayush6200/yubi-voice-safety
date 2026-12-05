"""Pydantic v2 request and response schemas with strict input validation."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


SpeakerRole = Literal["user", "agent", "system", "customer", "assistant"]
SeverityLevel = Literal["critical", "high", "medium", "low"]
EvaluationStatus = Literal["pending", "processing", "completed", "failed", "dead_letter"]


class TranscriptTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn_index: Optional[int] = Field(default=None, ge=0)
    speaker: SpeakerRole
    text: str = Field(..., min_length=1, max_length=10000)
    timestamp: Optional[datetime] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @field_validator("text")
    @classmethod
    def strip_and_check_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Transcript turn text cannot be empty or whitespace only")
        return cleaned


class ConversationIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_conversation_id: str = Field(..., min_length=1, max_length=128)
    idempotency_key: Optional[str] = Field(default=None, min_length=1, max_length=128)
    agent_id: str = Field(..., min_length=1, max_length=128)
    channel: Literal["voice", "phone", "ivr", "simulated"] = "voice"
    caller_id: Optional[str] = Field(default=None, max_length=64)
    language: str = Field(default="en", min_length=2, max_length=16)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    transcript: List[TranscriptTurn] = Field(..., min_length=1, max_length=500)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("external_conversation_id", "agent_id")
    @classmethod
    def check_non_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Identifier cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def check_timestamps(self) -> "ConversationIngestRequest":
        if self.started_at and self.ended_at and self.ended_at < self.started_at:
            raise ValueError("ended_at cannot be earlier than started_at")
        return self


class BatchIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversations: List[ConversationIngestRequest] = Field(..., min_length=1, max_length=500)
    async_mode: bool = True


class IngestResponse(BaseModel):
    conversation_id: str
    external_conversation_id: str
    evaluation_id: str
    status: str
    duplicate: bool = False
    correlation_id: str


class BatchIngestResponse(BaseModel):
    accepted: int
    duplicates: int
    failed: int
    results: List[IngestResponse]
    errors: List[Dict[str, Any]] = Field(default_factory=list)


class ViolationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    policy_id: str
    policy_version: str
    category: str
    severity: str
    confidence: float
    turn_index: Optional[int] = None
    speaker: Optional[str] = None
    evidence_excerpt: str
    explanation: str
    recommended_action: str
    detector_type: str
    created_at: datetime


class EvaluationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    status: str
    policy_version: str
    overall_risk_score: float
    risk_category: str
    highest_severity: str
    model_confidence: float
    evaluation_uncertainty: float
    violation_count: int
    critical_violation_count: int
    explanation: str
    recommended_action: str
    evaluator_mode: str
    invariant_checks_passed: bool
    invariant_report_json: Dict[str, Any]
    processing_latency_ms: float
    retry_count: int
    error_message: Optional[str] = None
    correlation_id: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    violations: List[ViolationOut] = Field(default_factory=list)


class ConversationSummaryOut(BaseModel):
    id: str
    external_conversation_id: str
    agent_id: str
    channel: str
    language: str
    turn_count: int
    created_at: datetime
    evaluation_id: Optional[str] = None
    evaluation_status: Optional[str] = None
    overall_risk_score: Optional[float] = None
    risk_category: Optional[str] = None
    highest_severity: Optional[str] = None
    violation_count: Optional[int] = None
    critical_violation_count: Optional[int] = None


class ConversationDetailOut(BaseModel):
    id: str
    external_conversation_id: str
    idempotency_key: Optional[str] = None
    agent_id: str
    channel: str
    caller_id_masked: Optional[str] = None
    language: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    turn_count: int
    transcript: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    correlation_id: str
    created_at: datetime
    evaluation: Optional[EvaluationOut] = None


class PaginatedConversationsOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[ConversationSummaryOut]


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: str
    severity: str
    version: str
    description: str
    is_active: bool
    rules_json: Dict[str, Any]
    recommended_action: str
    updated_at: datetime


class PolicyUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    severity: Optional[SeverityLevel] = None
    is_active: Optional[bool] = None
    recommended_action: Optional[str] = Field(default=None, min_length=3, max_length=255)


class PolicyCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^POL-[A-Z0-9\-]{3,40}$")
    name: str = Field(..., min_length=3, max_length=128)
    category: str = Field(..., min_length=2, max_length=64)
    severity: SeverityLevel
    version: str = Field(default="1.0.0", min_length=1, max_length=32)
    description: str = Field(..., min_length=5, max_length=1000)
    is_active: bool = True
    rules_json: Dict[str, Any]
    recommended_action: str = Field(..., min_length=3, max_length=255)


class DashboardMetricsOut(BaseModel):
    total_conversations: int
    safe_conversations: int
    flagged_conversations: int
    critical_violations: int
    average_risk_score: float
    avg_processing_latency_ms: float
    status_breakdown: Dict[str, int]
    severity_breakdown: Dict[str, int]
    category_breakdown: Dict[str, int]
    risk_distribution: List[Dict[str, Any]]
    recent_evaluations: List[ConversationSummaryOut]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
