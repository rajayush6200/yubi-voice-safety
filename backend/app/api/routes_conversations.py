"""Conversation ingestion, inspection, and evaluation lifecycle routes."""

import json
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.app.core.config import get_settings
from backend.app.core.logging import correlation_id_ctx
from backend.app.core.security import AuthenticatedUser, get_current_user, require_roles
from backend.app.database.session import get_db
from backend.app.models.entities import Conversation, Evaluation
from backend.app.schemas.schemas import (
    BatchIngestRequest,
    BatchIngestResponse,
    ConversationDetailOut,
    ConversationIngestRequest,
    ConversationSummaryOut,
    EvaluationOut,
    IngestResponse,
    PaginatedConversationsOut,
)
from backend.app.services.evaluation_service import ingest_conversation, process_evaluation
from backend.app.workers.queue_worker import evaluation_queue

router = APIRouter(tags=["Conversations & Evaluations"])


def _dispatch_evaluation(db: Session, evaluation_id: str, async_mode: bool) -> str:
    """Enqueue evaluation to background worker or process synchronously."""
    cfg = get_settings()
    if async_mode:
        if cfg.use_celery:
            from backend.app.workers.celery_app import evaluate_conversation_task

            evaluate_conversation_task.delay(evaluation_id)
            return "pending"
        if evaluation_queue.enqueue_nowait(evaluation_id):
            return "pending"
    ev = process_evaluation(db, evaluation_id)
    return ev.status


@router.post("/conversations/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_single_conversation(
    payload: ConversationIngestRequest,
    async_mode: bool = Query(default=False, description="Process asynchronously in background queue"),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles(["admin", "auditor"])),
) -> IngestResponse:
    corr_id = correlation_id_ctx.get()
    conv, ev, is_dup = ingest_conversation(db, payload, corr_id, actor=current_user.username)
    current_status = ev.status
    if not is_dup and ev.status == "pending":
        current_status = _dispatch_evaluation(db, ev.id, async_mode=async_mode)

    return IngestResponse(
        conversation_id=conv.id,
        external_conversation_id=conv.external_conversation_id,
        evaluation_id=ev.id,
        status=current_status,
        duplicate=is_dup,
        correlation_id=corr_id,
    )


@router.post("/conversations/batch", response_model=BatchIngestResponse)
def ingest_batch_conversations(
    payload: BatchIngestRequest,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles(["admin", "auditor"])),
) -> BatchIngestResponse:
    corr_id = correlation_id_ctx.get()
    results: list[IngestResponse] = []
    errors: list[dict] = []
    accepted = 0
    duplicates = 0

    for item in payload.conversations:
        try:
            conv, ev, is_dup = ingest_conversation(db, item, corr_id, actor=current_user.username)
            st = ev.status
            if not is_dup and ev.status == "pending":
                st = _dispatch_evaluation(db, ev.id, async_mode=payload.async_mode)
            if is_dup:
                duplicates += 1
            else:
                accepted += 1
            results.append(
                IngestResponse(
                    conversation_id=conv.id,
                    external_conversation_id=conv.external_conversation_id,
                    evaluation_id=ev.id,
                    status=st,
                    duplicate=is_dup,
                    correlation_id=corr_id,
                )
            )
        except Exception as exc:
            errors.append(
                {
                    "external_conversation_id": item.external_conversation_id,
                    "error": str(exc),
                }
            )

    return BatchIngestResponse(
        accepted=accepted,
        duplicates=duplicates,
        failed=len(errors),
        results=results,
        errors=errors,
    )


@router.post("/conversations/upload", response_model=BatchIngestResponse)
async def upload_transcript_file(
    file: UploadFile = File(...),
    async_mode: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles(["admin", "auditor"])),
) -> BatchIngestResponse:
    cfg = get_settings()
    if not file.filename or not file.filename.lower().endswith(".json"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .json transcript files are accepted",
        )
    raw_bytes = await file.read(cfg.max_upload_bytes + 1)
    if len(raw_bytes) > cfg.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {cfg.max_upload_bytes} bytes",
        )
    try:
        parsed = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed JSON file",
        ) from exc

    items = parsed if isinstance(parsed, list) else parsed.get("conversations", [parsed])
    validated_items = [ConversationIngestRequest.model_validate(x) for x in items]
    batch_req = BatchIngestRequest(conversations=validated_items, async_mode=async_mode)
    return ingest_batch_conversations(batch_req, db=db, current_user=current_user)


@router.get("/conversations", response_model=PaginatedConversationsOut)
def list_conversations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, max_length=128),
    risk_category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    eval_status: Optional[str] = Query(default=None, alias="status"),
    agent_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(get_current_user),
) -> PaginatedConversationsOut:
    query = db.query(Conversation, Evaluation).outerjoin(
        Evaluation, Evaluation.conversation_id == Conversation.id
    )

    if search:
        like_term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Conversation.external_conversation_id.ilike(like_term),
                Conversation.agent_id.ilike(like_term),
                Evaluation.explanation.ilike(like_term),
            )
        )
    if risk_category:
        query = query.filter(Evaluation.risk_category == risk_category)
    if severity:
        query = query.filter(Evaluation.highest_severity == severity)
    if eval_status:
        query = query.filter(Evaluation.status == eval_status)
    if agent_id:
        query = query.filter(Conversation.agent_id == agent_id)

    total = query.count()
    rows = (
        query.order_by(Conversation.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        ConversationSummaryOut(
            id=c.id,
            external_conversation_id=c.external_conversation_id,
            agent_id=c.agent_id,
            channel=c.channel,
            language=c.language,
            turn_count=c.turn_count,
            created_at=c.created_at,
            evaluation_id=e.id if e else None,
            evaluation_status=e.status if e else None,
            overall_risk_score=e.overall_risk_score if e else None,
            risk_category=e.risk_category if e else None,
            highest_severity=e.highest_severity if e else None,
            violation_count=e.violation_count if e else None,
            critical_violation_count=e.critical_violation_count if e else None,
        )
        for c, e in rows
    ]
    return PaginatedConversationsOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation_detail(
    conversation_id: str,
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(get_current_user),
) -> ConversationDetailOut:
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.evaluation).joinedload(Evaluation.violations))
        .filter(
            or_(
                Conversation.id == conversation_id,
                Conversation.external_conversation_id == conversation_id,
            )
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    return ConversationDetailOut(
        id=conv.id,
        external_conversation_id=conv.external_conversation_id,
        idempotency_key=conv.idempotency_key,
        agent_id=conv.agent_id,
        channel=conv.channel,
        caller_id_masked=conv.caller_id_masked,
        language=conv.language,
        started_at=conv.started_at,
        ended_at=conv.ended_at,
        turn_count=conv.turn_count,
        transcript=conv.transcript_json,
        metadata=conv.metadata_json,
        correlation_id=conv.correlation_id,
        created_at=conv.created_at,
        evaluation=EvaluationOut.model_validate(conv.evaluation) if conv.evaluation else None,
    )


@router.post("/evaluations/{evaluation_id}/retry", response_model=EvaluationOut)
def retry_evaluation(
    evaluation_id: str,
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(require_roles(["admin", "auditor"])),
) -> EvaluationOut:
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found")
    ev.status = "pending"
    db.commit()
    processed = process_evaluation(db, ev.id)
    return EvaluationOut.model_validate(processed)
