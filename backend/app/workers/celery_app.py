"""Optional Celery + Redis distributed worker configuration for horizontal scaling."""

from celery import Celery
from backend.app.core.config import get_settings
from backend.app.database.session import SessionLocal
from backend.app.services.evaluation_service import process_evaluation

settings = get_settings()

celery_app = Celery(
    "yubi_voice_safety",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=4,
    task_default_retry_delay=5,
)


@celery_app.task(bind=True, max_retries=3, name="evaluate_conversation_task")
def evaluate_conversation_task(self, evaluation_id: str) -> dict:
    db = SessionLocal()
    try:
        ev = process_evaluation(db, evaluation_id)
        return {"evaluation_id": ev.id, "status": ev.status, "risk_score": ev.overall_risk_score}
    except Exception as exc:
        raise self.retry(exc=exc)
    finally:
        db.close()
