"""FastAPI application entrypoint with middleware, lifespan, and route registration."""

import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from backend.app.api.routes_analytics import router as analytics_router
from backend.app.api.routes_auth import router as auth_router
from backend.app.api.routes_conversations import router as conversations_router
from backend.app.api.routes_policies import router as policies_router
from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging, correlation_id_ctx, get_logger
from backend.app.core.security import hash_password
from backend.app.database.session import SessionLocal, init_db
from backend.app.models.entities import User
from backend.app.policies.loader import sync_policies_to_db
from backend.app.workers.queue_worker import evaluation_queue

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger("main")

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit_default])


def _seed_default_users() -> None:
    """Seed users from environment variables if user table is empty."""
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            candidates = [
                ("admin", settings.seed_admin_password, "admin"),
                ("auditor", settings.seed_auditor_password, "auditor"),
                ("viewer", settings.seed_viewer_password, "viewer"),
            ]
            seeded = 0
            for uname, pwd, role in candidates:
                if pwd:
                    db.add(User(username=uname, hashed_password=hash_password(pwd), role=role))
                    seeded += 1
            if seeded:
                db.commit()
                logger.info("seeded_default_users", count=seeded)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        sync_policies_to_db(db)
    finally:
        db.close()
    _seed_default_users()
    await evaluation_queue.start()
    yield
    await evaluation_queue.stop()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Enterprise AI Voice Agent Safety & Invariant Verification Framework",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_and_timing_middleware(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    token = correlation_id_ctx.set(corr_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        response.headers["X-Correlation-ID"] = corr_id
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        return response
    except Exception as exc:
        logger.error("unhandled_api_error", path=request.url.path, error=str(exc))
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "correlation_id": corr_id},
        )
    finally:
        correlation_id_ctx.reset(token)


@app.get("/health", tags=["Health"])
@app.get("/api/v1/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
        "queue_depth": evaluation_queue.qsize,
        "llm_evaluator_enabled": settings.enable_llm_evaluator,
    }


app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(conversations_router, prefix=settings.api_v1_prefix)
app.include_router(policies_router, prefix=settings.api_v1_prefix)
app.include_router(analytics_router, prefix=settings.api_v1_prefix)
