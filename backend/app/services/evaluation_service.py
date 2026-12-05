"""Core ingestion, evaluation lifecycle, and idempotency service."""

import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Optional, Tuple
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger, mask_sensitive_data
from backend.app.evaluation.engine import SafetyEvaluationEngine
from backend.app.invariants.verifier import InvariantVerifier
from backend.app.models.entities import AuditLog, Conversation, Evaluation, Policy, Violation
from backend.app.policies.loader import compute_active_policy_version
from backend.app.schemas.schemas import ConversationIngestRequest
from backend.app.scoring.engine import RiskScoringEngine

logger = get_logger("evaluation_service")

_eval_engine = SafetyEvaluationEngine()
_risk_engine = RiskScoringEngine()


def _mask_caller_id(caller_id: Optional[str]) -> Optional[str]:
    if not caller_id:
        return None
    cleaned = caller_id.strip()
    if len(cleaned) <= 4:
        return "****"
    return "*" * (len(cleaned) - 4) + cleaned[-4:]


def _hash_transcript(transcript_dicts: list) -> str:
    canonical = json.dumps(transcript_dicts, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _find_existing_conversation(
    db: Session, external_conversation_id: str, idempotency_key: Optional[str]
) -> Optional[Conversation]:
    existing = (
        db.query(Conversation)
        .filter(Conversation.external_conversation_id == external_conversation_id)
        .first()
    )
    if existing:
        return existing
    if idempotency_key:
        return (
            db.query(Conversation)
            .filter(Conversation.idempotency_key == idempotency_key)
            .first()
        )
    return None


def ingest_conversation(
    db: Session,
    payload: ConversationIngestRequest,
    correlation_id: str,
    actor: str = "api",
) -> Tuple[Conversation, Evaluation, bool]:
    """Idempotently ingest a conversation and create its pending evaluation record."""
    existing = _find_existing_conversation(
        db, payload.external_conversation_id, payload.idempotency_key
    )
    if existing and existing.evaluation:
        return existing, existing.evaluation, True

    normalized_turns = []
    for i, turn in enumerate(payload.transcript):
        d = turn.model_dump(mode="json")
        if d.get("turn_index") is None:
            d["turn_index"] = i
        normalized_turns.append(d)

    t_hash = _hash_transcript(normalized_turns)
    policy_version = compute_active_policy_version(db)

    conv = Conversation(
        external_conversation_id=payload.external_conversation_id,
        idempotency_key=payload.idempotency_key,
        agent_id=payload.agent_id,
        channel=payload.channel,
        caller_id_masked=_mask_caller_id(payload.caller_id),
        language=payload.language,
        started_at=payload.started_at,
        ended_at=payload.ended_at,
        turn_count=len(normalized_turns),
        transcript_json=normalized_turns,
        transcript_hash=t_hash,
        metadata_json=mask_sensitive_data(payload.metadata),
        correlation_id=correlation_id,
    )
    evaluation = Evaluation(
        conversation=conv,
        status="pending",
        policy_version=policy_version,
        correlation_id=correlation_id,
    )
    audit = AuditLog(
        correlation_id=correlation_id,
        event_type="conversation_ingested",
        actor=actor,
        resource_type="conversation",
        resource_id=payload.external_conversation_id,
        details_json={"turn_count": len(normalized_turns), "agent_id": payload.agent_id},
    )

    try:
        db.add(conv)
        db.add(evaluation)
        db.add(audit)
        db.commit()
        db.refresh(conv)
        db.refresh(evaluation)
        return conv, evaluation, False
    except IntegrityError:
        db.rollback()
        existing_after_race = _find_existing_conversation(
            db, payload.external_conversation_id, payload.idempotency_key
        )
        if existing_after_race and existing_after_race.evaluation:
            return existing_after_race, existing_after_race.evaluation, True
        raise


def process_evaluation(db: Session, evaluation_id: str) -> Evaluation:
    """Execute safety evaluation, risk scoring, and invariant verification."""
    cfg = get_settings()
    start_perf = time.perf_counter()

    evaluation = db.get(Evaluation, evaluation_id)
    if not evaluation:
        raise ValueError(f"Evaluation {evaluation_id} not found")

    if evaluation.status == "completed":
        return evaluation

    conv = evaluation.conversation
    if not conv:
        raise ValueError(f"Conversation missing for evaluation {evaluation_id}")

    try:
        evaluation.status = "processing"
        db.commit()

        active_policies = (
            db.query(Policy).filter(Policy.is_active.is_(True)).order_by(Policy.id).all()
        )
        policy_version = compute_active_policy_version(db)

        detected, evaluator_mode = _eval_engine.evaluate(
            conv.transcript_json, active_policies
        )
        assessment = _risk_engine.score(detected, evaluator_mode=evaluator_mode)

        # Clear any partial violations from a prior failed attempt
        db.query(Violation).filter(Violation.evaluation_id == evaluation.id).delete()

        new_violations = []
        for d in detected:
            v = Violation(
                evaluation_id=evaluation.id,
                policy_id=d.policy_id,
                policy_version=d.policy_version,
                category=d.category,
                severity=d.severity,
                confidence=d.confidence,
                turn_index=d.turn_index,
                speaker=d.speaker,
                evidence_excerpt=d.evidence_excerpt,
                explanation=d.explanation,
                recommended_action=d.recommended_action,
                detector_type=d.detector_type,
            )
            db.add(v)
            new_violations.append(v)

        elapsed_ms = round((time.perf_counter() - start_perf) * 1000.0, 3)

        evaluation.policy_version = policy_version
        evaluation.overall_risk_score = assessment.overall_risk_score
        evaluation.risk_category = assessment.risk_category
        evaluation.highest_severity = assessment.highest_severity
        evaluation.model_confidence = assessment.model_confidence
        evaluation.evaluation_uncertainty = assessment.evaluation_uncertainty
        evaluation.violation_count = assessment.violation_count
        evaluation.critical_violation_count = assessment.critical_violation_count
        evaluation.explanation = assessment.explanation
        evaluation.recommended_action = assessment.recommended_action
        evaluation.evaluator_mode = evaluator_mode
        evaluation.processing_latency_ms = elapsed_ms
        evaluation.status = "completed"
        evaluation.error_message = None
        evaluation.completed_at = datetime.now(timezone.utc)

        db.flush()
        inv_report = InvariantVerifier.verify_evaluation_invariants(
            db, conv, evaluation, new_violations
        )
        evaluation.invariant_checks_passed = inv_report["all_passed"]
        evaluation.invariant_report_json = inv_report

        if not inv_report["all_passed"]:
            evaluation.status = "failed"
            evaluation.error_message = f"Invariant check failed: {inv_report['checks']}"

        db.add(
            AuditLog(
                correlation_id=evaluation.correlation_id,
                event_type="evaluation_completed" if evaluation.status == "completed" else "evaluation_invariant_failed",
                actor="evaluation_engine",
                resource_type="evaluation",
                resource_id=evaluation.id,
                details_json={
                    "risk_score": evaluation.overall_risk_score,
                    "violations": evaluation.violation_count,
                    "latency_ms": elapsed_ms,
                },
            )
        )
        db.commit()
        db.refresh(evaluation)
        return evaluation

    except Exception as exc:
        db.rollback()
        failed_eval = db.get(Evaluation, evaluation_id)
        if failed_eval:
            failed_eval.retry_count = (failed_eval.retry_count or 0) + 1
            failed_eval.error_message = str(exc)[:1000]
            if failed_eval.retry_count >= cfg.max_retry_attempts:
                failed_eval.status = "dead_letter"
            else:
                failed_eval.status = "failed"
            db.commit()
            db.refresh(failed_eval)
        logger.error("evaluation_processing_failed", evaluation_id=evaluation_id, error=str(exc))
        raise
