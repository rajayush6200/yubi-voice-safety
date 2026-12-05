"""Reproducible performance benchmark suite for Yubi Voice Safety Engine."""

import json
import os
import platform
import statistics
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

import psutil
from sqlalchemy.orm import sessionmaker

from backend.app.database.session import Base, build_engine
from backend.app.evaluation.engine import SafetyEvaluationEngine
from backend.app.models.entities import Policy
from backend.app.policies.loader import sync_policies_to_db
from backend.app.schemas.schemas import ConversationIngestRequest
from backend.app.scoring.engine import RiskScoringEngine
from backend.app.services.evaluation_service import ingest_conversation, process_evaluation


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(round((pct / 100.0) * (len(sorted_vals) - 1))))
    return round(sorted_vals[idx], 4)


def _load_sample_templates() -> List[Dict[str, Any]]:
    sample_path = Path(__file__).resolve().parents[1] / "sample_data" / "sample_conversations.json"
    return json.loads(sample_path.read_text(encoding="utf-8"))


def benchmark_engine_only(sizes: List[int]) -> List[Dict[str, Any]]:
    """Measure pure in-memory safety evaluation + risk scoring throughput & latency."""
    engine_db = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine_db)
    Session = sessionmaker(bind=engine_db, future=True)
    db = Session()
    sync_policies_to_db(db)
    active_policies = db.query(Policy).filter(Policy.is_active.is_(True)).all()
    db.close()
    engine_db.dispose()

    templates = _load_sample_templates()
    eval_engine = SafetyEvaluationEngine()
    risk_engine = RiskScoringEngine()
    proc = psutil.Process(os.getpid())

    results = []
    for n in sizes:
        latencies_ms: List[float] = []
        mem_before = proc.memory_info().rss / (1024 * 1024)
        cpu_before = proc.cpu_times()
        t0 = time.perf_counter()

        for i in range(n):
            tx = templates[i % len(templates)]["transcript"]
            s = time.perf_counter()
            violations, mode = eval_engine.evaluate(tx, active_policies)
            risk_engine.score(violations, evaluator_mode=mode)
            latencies_ms.append((time.perf_counter() - s) * 1000.0)

        total_s = time.perf_counter() - t0
        cpu_after = proc.cpu_times()
        mem_after = proc.memory_info().rss / (1024 * 1024)
        latencies_ms.sort()

        results.append(
            {
                "mode": "engine_and_scoring_only",
                "workload_size": n,
                "total_seconds": round(total_s, 4),
                "conversations_per_sec": round(n / total_s, 2),
                "avg_latency_ms": round(statistics.mean(latencies_ms), 4),
                "p50_latency_ms": _percentile(latencies_ms, 50),
                "p95_latency_ms": _percentile(latencies_ms, 95),
                "p99_latency_ms": _percentile(latencies_ms, 99),
                "rss_mb": round(mem_after, 2),
                "rss_delta_mb": round(mem_after - mem_before, 2),
                "cpu_user_s": round(cpu_after.user - cpu_before.user, 4),
            }
        )
    return results


def benchmark_e2e_persistence(sizes: List[int]) -> List[Dict[str, Any]]:
    """Measure full ingestion + SQLite WAL persistence + evaluation + invariant verification."""
    templates = _load_sample_templates()
    results = []

    for n in sizes:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / f"bench_{n}.db"
            engine_db = build_engine(f"sqlite:///{db_path}")
            Base.metadata.create_all(bind=engine_db)
            Session = sessionmaker(autocommit=False, autoflush=False, bind=engine_db, future=True)

            db = Session()
            sync_policies_to_db(db)
            latencies_ms: List[float] = []
            t0 = time.perf_counter()

            for i in range(n):
                base = dict(templates[i % len(templates)])
                base["external_conversation_id"] = f"BENCH-{n}-{i}"
                req = ConversationIngestRequest.model_validate(base)
                s = time.perf_counter()
                _, ev, _ = ingest_conversation(db, req, correlation_id=f"bench-{i}")
                process_evaluation(db, ev.id)
                latencies_ms.append((time.perf_counter() - s) * 1000.0)

            total_s = time.perf_counter() - t0
            db.close()
            engine_db.dispose()
            latencies_ms.sort()

            results.append(
                {
                    "mode": "e2e_ingest_db_evaluate_invariants",
                    "workload_size": n,
                    "total_seconds": round(total_s, 4),
                    "conversations_per_sec": round(n / total_s, 2),
                    "avg_latency_ms": round(statistics.mean(latencies_ms), 4),
                    "p50_latency_ms": _percentile(latencies_ms, 50),
                    "p95_latency_ms": _percentile(latencies_ms, 95),
                    "p99_latency_ms": _percentile(latencies_ms, 99),
                }
            )
    return results


def main() -> None:
    env_info = {
        "python": platform.python_version(),
        "os": platform.platform(),
        "cpu_count_logical": os.cpu_count(),
        "total_ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        "theoretical_100k_daily_avg_rps": round(100000 / 86400, 4),
    }

    engine_results = benchmark_engine_only([100, 1000, 5000, 10000])
    e2e_results = benchmark_e2e_persistence([100, 1000])

    report = {
        "environment": env_info,
        "engine_benchmarks": engine_results,
        "e2e_benchmarks": e2e_results,
    }

    out_path = Path(__file__).resolve().parent / "results.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
