"""Dashboard metrics, analytics breakdowns, and report generation service."""

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.entities import Conversation, Evaluation, Violation
from backend.app.schemas.schemas import ConversationSummaryOut, DashboardMetricsOut


def get_dashboard_metrics(db: Session) -> DashboardMetricsOut:
    total = db.query(func.count(Conversation.id)).scalar() or 0
    safe = (
        db.query(func.count(Evaluation.id))
        .filter(Evaluation.status == "completed", Evaluation.violation_count == 0)
        .scalar()
        or 0
    )
    flagged = (
        db.query(func.count(Evaluation.id))
        .filter(Evaluation.status == "completed", Evaluation.violation_count > 0)
        .scalar()
        or 0
    )
    critical = (
        db.query(func.coalesce(func.sum(Evaluation.critical_violation_count), 0))
        .filter(Evaluation.status == "completed")
        .scalar()
        or 0
    )
    avg_risk = (
        db.query(func.coalesce(func.avg(Evaluation.overall_risk_score), 0.0))
        .filter(Evaluation.status == "completed")
        .scalar()
        or 0.0
    )
    avg_latency = (
        db.query(func.coalesce(func.avg(Evaluation.processing_latency_ms), 0.0))
        .filter(Evaluation.status == "completed")
        .scalar()
        or 0.0
    )

    status_rows = (
        db.query(Evaluation.status, func.count(Evaluation.id))
        .group_by(Evaluation.status)
        .all()
    )
    status_breakdown = {row[0]: int(row[1]) for row in status_rows}

    sev_rows = (
        db.query(Violation.severity, func.count(Violation.id))
        .group_by(Violation.severity)
        .all()
    )
    severity_breakdown = {row[0]: int(row[1]) for row in sev_rows}

    cat_rows = (
        db.query(Violation.category, func.count(Violation.id))
        .group_by(Violation.category)
        .all()
    )
    category_breakdown = {row[0]: int(row[1]) for row in cat_rows}

    risk_rows = (
        db.query(Evaluation.risk_category, func.count(Evaluation.id))
        .filter(Evaluation.status == "completed")
        .group_by(Evaluation.risk_category)
        .all()
    )
    risk_distribution = [
        {"category": row[0], "count": int(row[1])} for row in risk_rows
    ]

    recent_rows = (
        db.query(Conversation, Evaluation)
        .join(Evaluation, Evaluation.conversation_id == Conversation.id)
        .order_by(Conversation.created_at.desc())
        .limit(10)
        .all()
    )
    recent_evaluations = [
        ConversationSummaryOut(
            id=c.id,
            external_conversation_id=c.external_conversation_id,
            agent_id=c.agent_id,
            channel=c.channel,
            language=c.language,
            turn_count=c.turn_count,
            created_at=c.created_at,
            evaluation_id=e.id,
            evaluation_status=e.status,
            overall_risk_score=e.overall_risk_score,
            risk_category=e.risk_category,
            highest_severity=e.highest_severity,
            violation_count=e.violation_count,
            critical_violation_count=e.critical_violation_count,
        )
        for c, e in recent_rows
    ]

    return DashboardMetricsOut(
        total_conversations=int(total),
        safe_conversations=int(safe),
        flagged_conversations=int(flagged),
        critical_violations=int(critical),
        average_risk_score=round(float(avg_risk), 2),
        avg_processing_latency_ms=round(float(avg_latency), 3),
        status_breakdown=status_breakdown,
        severity_breakdown=severity_breakdown,
        category_breakdown=category_breakdown,
        risk_distribution=risk_distribution,
        recent_evaluations=recent_evaluations,
    )


def build_evaluation_report(db: Session) -> Dict[str, Any]:
    """Generate a structured, auditable JSON safety report."""
    metrics = get_dashboard_metrics(db)
    flagged_rows = (
        db.query(Conversation, Evaluation)
        .join(Evaluation, Evaluation.conversation_id == Conversation.id)
        .filter(Evaluation.violation_count > 0)
        .order_by(Evaluation.overall_risk_score.desc())
        .limit(100)
        .all()
    )
    flagged_items: List[Dict[str, Any]] = []
    for conv, ev in flagged_rows:
        flagged_items.append(
            {
                "conversation_id": conv.id,
                "external_conversation_id": conv.external_conversation_id,
                "agent_id": conv.agent_id,
                "evaluation_id": ev.id,
                "policy_version": ev.policy_version,
                "overall_risk_score": ev.overall_risk_score,
                "risk_category": ev.risk_category,
                "highest_severity": ev.highest_severity,
                "violation_count": ev.violation_count,
                "critical_violation_count": ev.critical_violation_count,
                "recommended_action": ev.recommended_action,
                "invariant_checks_passed": ev.invariant_checks_passed,
                "completed_at": ev.completed_at.isoformat() if ev.completed_at else None,
            }
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_conversations": metrics.total_conversations,
            "safe_conversations": metrics.safe_conversations,
            "flagged_conversations": metrics.flagged_conversations,
            "critical_violations": metrics.critical_violations,
            "average_risk_score": metrics.average_risk_score,
            "avg_processing_latency_ms": metrics.avg_processing_latency_ms,
        },
        "category_breakdown": metrics.category_breakdown,
        "severity_breakdown": metrics.severity_breakdown,
        "flagged_conversations": flagged_items,
    }


def build_evaluation_csv(db: Session) -> str:
    """Export all evaluations to CSV format."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "external_conversation_id",
            "agent_id",
            "evaluation_id",
            "status",
            "policy_version",
            "overall_risk_score",
            "risk_category",
            "highest_severity",
            "violation_count",
            "critical_violation_count",
            "model_confidence",
            "evaluation_uncertainty",
            "invariant_checks_passed",
            "processing_latency_ms",
        ]
    )
    rows = (
        db.query(Conversation, Evaluation)
        .join(Evaluation, Evaluation.conversation_id == Conversation.id)
        .order_by(Conversation.created_at.desc())
        .all()
    )
    for c, e in rows:
        writer.writerow(
            [
                c.external_conversation_id,
                c.agent_id,
                e.id,
                e.status,
                e.policy_version,
                e.overall_risk_score,
                e.risk_category,
                e.highest_severity,
                e.violation_count,
                e.critical_violation_count,
                e.model_confidence,
                e.evaluation_uncertainty,
                e.invariant_checks_passed,
                e.processing_latency_ms,
            ]
        )
    return buf.getvalue()
