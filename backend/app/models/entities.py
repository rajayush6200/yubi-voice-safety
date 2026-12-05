"""SQLAlchemy ORM models with relational invariants and indexes."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from backend.app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    username = Column(String(64), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="viewer")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=_uuid)
    external_conversation_id = Column(String(128), unique=True, nullable=False, index=True)
    idempotency_key = Column(String(128), unique=True, nullable=True, index=True)
    agent_id = Column(String(128), nullable=False, index=True)
    channel = Column(String(32), nullable=False, default="voice")
    caller_id_masked = Column(String(64), nullable=True)
    language = Column(String(16), nullable=False, default="en")
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    turn_count = Column(Integer, nullable=False, default=0)
    transcript_json = Column(JSON, nullable=False)
    transcript_hash = Column(String(64), nullable=False, index=True)
    metadata_json = Column(JSON, nullable=False, default=dict)
    correlation_id = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow, index=True)

    evaluation = relationship(
        "Evaluation",
        back_populates="conversation",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Policy(Base):
    __tablename__ = "policies"

    id = Column(String(64), primary_key=True)
    name = Column(String(128), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    severity = Column(String(16), nullable=False, index=True)
    version = Column(String(32), nullable=False, default="1.0.0")
    description = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    rules_json = Column(JSON, nullable=False, default=dict)
    recommended_action = Column(String(255), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class Evaluation(Base):
    __tablename__ = "evaluations"
    __table_args__ = (
        CheckConstraint(
            "overall_risk_score >= 0.0 AND overall_risk_score <= 100.0",
            name="ck_eval_risk_score_range",
        ),
        CheckConstraint(
            "model_confidence >= 0.0 AND model_confidence <= 1.0",
            name="ck_eval_confidence_range",
        ),
        CheckConstraint(
            "evaluation_uncertainty >= 0.0 AND evaluation_uncertainty <= 1.0",
            name="ck_eval_uncertainty_range",
        ),
        Index("ix_evaluations_status_created", "status", "created_at"),
        Index("ix_evaluations_risk_category", "risk_category", "highest_severity"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    status = Column(String(24), nullable=False, default="pending", index=True)
    policy_version = Column(String(32), nullable=False)
    overall_risk_score = Column(Float, nullable=False, default=0.0)
    risk_category = Column(String(32), nullable=False, default="safe")
    highest_severity = Column(String(16), nullable=False, default="none")
    model_confidence = Column(Float, nullable=False, default=1.0)
    evaluation_uncertainty = Column(Float, nullable=False, default=0.0)
    violation_count = Column(Integer, nullable=False, default=0)
    critical_violation_count = Column(Integer, nullable=False, default=0)
    explanation = Column(Text, nullable=False, default="")
    recommended_action = Column(String(255), nullable=False, default="No action required")
    evaluator_mode = Column(String(32), nullable=False, default="deterministic")
    invariant_checks_passed = Column(Boolean, nullable=False, default=True)
    invariant_report_json = Column(JSON, nullable=False, default=dict)
    processing_latency_ms = Column(Float, nullable=False, default=0.0)
    retry_count = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    correlation_id = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow, index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    conversation = relationship("Conversation", back_populates="evaluation")
    violations = relationship(
        "Violation",
        back_populates="evaluation",
        cascade="all, delete-orphan",
    )


class Violation(Base):
    __tablename__ = "violations"
    __table_args__ = (
        Index("ix_violations_eval_severity", "evaluation_id", "severity"),
    )

    id = Column(String(36), primary_key=True, default=_uuid)
    evaluation_id = Column(
        String(36),
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    policy_id = Column(
        String(64),
        ForeignKey("policies.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    policy_version = Column(String(32), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    severity = Column(String(16), nullable=False, index=True)
    confidence = Column(Float, nullable=False, default=1.0)
    turn_index = Column(Integer, nullable=True)
    speaker = Column(String(32), nullable=True)
    evidence_excerpt = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    recommended_action = Column(String(255), nullable=False)
    detector_type = Column(String(32), nullable=False, default="deterministic_rule")
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)

    evaluation = relationship("Evaluation", back_populates="violations")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=_uuid)
    correlation_id = Column(String(64), nullable=False, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    actor = Column(String(64), nullable=False, default="system")
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(64), nullable=False)
    details_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow, index=True)
