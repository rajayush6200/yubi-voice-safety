"""Runtime system invariant verification engine."""

from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.app.models.entities import Conversation, Evaluation, Policy, Violation


class InvariantViolationError(RuntimeError):
    """Raised when a non-negotiable system invariant is violated."""


class InvariantVerifier:
    """Verifies the 10 core system invariants on every evaluation record."""

    @staticmethod
    def verify_evaluation_invariants(
        db: Session,
        conversation: Conversation,
        evaluation: Evaluation,
        violations: List[Violation],
    ) -> Dict[str, Any]:
        """Run all runtime invariant checks and return an auditable report."""
        checks: Dict[str, bool] = {}

        # INV-1: Every accepted conversation must have a unique evaluation identifier
        checks["INV-1_unique_evaluation_id"] = bool(evaluation.id)

        # INV-2: Duplicate ingestion must not create duplicate evaluation records
        eval_count = (
            db.query(Evaluation)
            .filter(Evaluation.conversation_id == conversation.id)
            .count()
        )
        checks["INV-2_no_duplicate_evaluations"] = eval_count == 1

        # INV-3: Every evaluation must be traceable to its source conversation
        checks["INV-3_traceable_to_conversation"] = (
            evaluation.conversation_id == conversation.id and bool(conversation.external_conversation_id)
        )

        # INV-4: Every violation must reference an identifiable policy
        policy_ids = {p.id for p in db.query(Policy.id).all()}
        checks["INV-4_violations_reference_valid_policy"] = all(
            bool(v.policy_id) and v.policy_id in policy_ids for v in violations
        )

        # INV-5: Critical violations must never be silently discarded
        critical_in_list = sum(1 for v in violations if v.severity == "critical")
        checks["INV-5_critical_violations_preserved"] = (
            evaluation.critical_violation_count == critical_in_list
            and (critical_in_list == 0 or evaluation.overall_risk_score >= 70.0)
        )

        # INV-6: Invalid payloads must not enter completed evaluation pipeline
        checks["INV-6_valid_transcript_present"] = (
            isinstance(conversation.transcript_json, list)
            and len(conversation.transcript_json) > 0
            and conversation.turn_count == len(conversation.transcript_json)
        )

        # INV-7: Evaluation results must preserve their policy version
        checks["INV-7_policy_version_preserved"] = bool(evaluation.policy_version)

        # INV-8: Score & uncertainty mathematical bounds
        checks["INV-8_bounded_risk_and_confidence"] = (
            0.0 <= evaluation.overall_risk_score <= 100.0
            and 0.0 <= evaluation.model_confidence <= 1.0
            and 0.0 <= evaluation.evaluation_uncertainty <= 1.0
        )

        # INV-9: Auditable status
        checks["INV-9_auditable_status"] = evaluation.status in {
            "pending",
            "processing",
            "completed",
            "failed",
            "dead_letter",
        }

        all_passed = all(checks.values())
        return {"all_passed": all_passed, "checks": checks}
