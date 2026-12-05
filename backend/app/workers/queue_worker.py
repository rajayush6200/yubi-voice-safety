"""Asynchronous background queue worker with bounded backpressure and retry support."""

import asyncio
from typing import Optional
from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger
from backend.app.database.session import SessionLocal
from backend.app.services.evaluation_service import process_evaluation

logger = get_logger("queue_worker")


class AsyncEvaluationQueue:
    """In-process bounded asyncio worker pool for local & single-node execution."""

    def __init__(self, maxsize: int = 10000, concurrency: int = 4) -> None:
        self._queue: Optional[asyncio.Queue[str]] = None
        self._workers: list[asyncio.Task] = []
        self._maxsize = maxsize
        self._concurrency = concurrency
        self._running = False

    async def start(self) -> None:
        if self._running:
            return
        self._queue = asyncio.Queue(maxsize=self._maxsize)
        self._running = True
        self._workers = [
            asyncio.create_task(self._worker_loop(i), name=f"eval-worker-{i}")
            for i in range(self._concurrency)
        ]
        logger.info("async_worker_pool_started", concurrency=self._concurrency)

    async def stop(self) -> None:
        self._running = False
        for task in self._workers:
            task.cancel()
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()
        logger.info("async_worker_pool_stopped")

    def enqueue_nowait(self, evaluation_id: str) -> bool:
        """Attempt non-blocking enqueue; returns False if queue is full (backpressure)."""
        if not self._queue or not self._running:
            return False
        try:
            self._queue.put_nowait(evaluation_id)
            return True
        except asyncio.QueueFull:
            return False

    @property
    def qsize(self) -> int:
        return self._queue.qsize() if self._queue else 0

    async def _worker_loop(self, worker_idx: int) -> None:
        assert self._queue is not None
        while self._running:
            try:
                evaluation_id = await self._queue.get()
                try:
                    await asyncio.to_thread(self._run_sync, evaluation_id)
                except Exception as exc:
                    logger.error(
                        "worker_task_error",
                        worker=worker_idx,
                        evaluation_id=evaluation_id,
                        error=str(exc),
                    )
                finally:
                    self._queue.task_done()
            except asyncio.CancelledError:
                break

    @staticmethod
    def _run_sync(evaluation_id: str) -> None:
        db = SessionLocal()
        try:
            process_evaluation(db, evaluation_id)
        finally:
            db.close()


_cfg = get_settings()
evaluation_queue = AsyncEvaluationQueue(
    maxsize=_cfg.queue_max_size, concurrency=_cfg.worker_concurrency
)
