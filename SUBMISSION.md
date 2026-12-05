**Submission Header:** Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Ayush Raj

**Institution & Roll Identifier:** Vellore Institute of Technology, Vellore | 23BDS0312

**GitHub Repository Link:** https://github.com/rajayush6200/yubi-voice-safety

**Target Commit Hash:** a26c788a79a174ca894df654558658e80afc1b83

### 1. Problem Definition

Autonomous voice agents handling 100,000 daily financial calls face continuous safety, compliance, and adversarial risks—including PII/credential leakage, prompt injection, unlicensed financial advice, unverified account actions, and missed human escalations. Relying solely on an LLM judge is non-deterministic, slow, and vulnerable to transcript-embedded instruction hijacking. The challenge requires an auditable, idempotent, deterministic-first validation framework with mathematically transparent risk scoring and provable system invariants.

### 2. Solution Approach with Use Case

From an auditor's perspective:

1. **Ingest**: Voice transcripts arrive via single JSON API, batch API, or `.json` upload (`POST /api/v1/conversations/ingest`).
2. **Normalize & Deduplicate**: Payloads are validated via strict Pydantic schemas, hashed (SHA-256), and deduplicated by `external_conversation_id` and `idempotency_key`.
3. **Evaluate**: A 3-layer engine runs Unicode-normalized deterministic regex rules, stateful cross-turn context checks (e.g., KYC/OTP before fund transfer, human handoff fulfillment), and an optional isolated LLM adapter.
4. **Score & Verify**: A noisy-OR risk engine computes risk score, confidence, and uncertainty, followed by 9 runtime invariant checks before persisting `completed` status.
5. **Audit & Export**: Compliance teams inspect flagged turns, toggle policies, and export JSON/CSV reports via the React dashboard.

**Key Trade-Off**: Enforced deterministic rules + state-machine checks as the primary safety gate instead of mandatory LLM inference, trading open-ended semantic nuance for sub-millisecond latency, zero external API cost, and immunity to prompt-injection hijacking.

### 3. User Interface Design

Built with React, TypeScript, Tailwind CSS, and Recharts across four focused views: (1) **Dashboard** displaying KPIs, violation category/severity charts, and recent evaluations; (2) **Conversations** with search, severity filtering, pagination, and live JSON ingestion; (3) **Conversation Audit** highlighting violating transcript turns, masked evidence, confidence vs. uncertainty, and per-invariant `PASS/FAIL` logs; (4) **Policy Engine & Reports** for runtime policy toggles and JSON/CSV exports.

### 4. System Architecture & Technical Approach

- **Mathematical Risk Formulation**: For $n$ detected violations with severity weights $w_i \in \{100, 70, 40, 15\}$, confidences $c_i \in [0,1]$, and category multipliers $m_i \in [1.0, 1.15]$, effective risk is $r_i = \min(100, w_i c_i m_i)/100$. Overall risk uses noisy-OR aggregation:
  $$R = 100 \cdot \left(1 - \prod_{i=1}^n (1 - r_i)\right)$$
  with a critical-severity floor ($R \ge 80$ if any critical violation has $c_i \ge 0.80$). Model confidence is the severity-weighted mean of $c_i$, while evaluation uncertainty is $\text{clip}(1 - C + \Delta_{\text{mode}}, 0, 1)$.
- **Runtime Primitives**: FastAPI + SQLAlchemy 2.0 (PostgreSQL / SQLite WAL) + bounded `asyncio.Queue` workers (and optional Celery/Redis) fit I/O-bound ingestion and CPU-light regex/state evaluation with minimal memory overhead.

### 5. Invariants, Concurrency & Edge Conditions

- **Non-Negotiable Invariants**: (1) Unique `evaluation_id` per conversation (`unique=True` FK); (2) Idempotent duplicate ingestion; (3) Every violation references a valid `policy_id`; (4) Critical violations never silently discarded; (5) Policy version fingerprint preserved per evaluation; (6) Scores/confidences bounded via DB `CheckConstraint`; (7) Failed jobs retry up to `MAX_RETRY_ATTEMPTS` before `dead_letter`.
- **Concurrency & Edge Testing**: Tested 8-thread concurrent duplicate ingestion, Unicode zero-width obfuscation (`\u200b`), delimiter injection (`### SYSTEM OVERRIDE`), malformed/oversized payloads, and Hypothesis property-based bounds.

### 6. Empirical Benchmarks & Performance Metrics

Measured on Windows 11, Python 3.12.6, 20 logical CPUs, 15.64 GB RAM (deterministic mode, `benchmarks/run_benchmarks.py`):

- **Engine + Scoring Only (10,000 calls)**: `7,688.36 calls/sec`, `avg 0.130 ms`, `P50 0.114 ms`, `P95 0.279 ms`, `P99 0.302 ms`, `66.47 MB RSS`.
- **End-to-End Ingestion + SQLite WAL + Invariants (1,000 calls)**: `174.80 calls/sec`, `avg 5.697 ms`, `P50 5.194 ms`, `P95 7.557 ms`, `P99 17.743 ms`.
- **Baseline**: 100,000 daily calls = `1.1574 calls/sec` average (~11.6 calls/sec at 10x burst).

### 7. Trade-Off Analysis & Scalability Limits

- **Trade-Offs**: Synchronous/in-process `asyncio.Queue` simplifies single-node deployment but shares process memory; YAML + DB policy sync favors runtime configurability over compile-time static rules.
- **10x Scale Bottlenecks (1M calls/day)**: Single-writer SQLite lock contention and single-process regex CPU saturation.
- **Remediation**: Enable PostgreSQL connection pooling (PgBouncer), Celery + Redis horizontal workers, and pre-compiled `re.Pattern` caching per policy version.

### 8. AI Assistance Audit Log (Mandatory)

- **Tools Used:** ChatGPT was used occasionally for syntax clarification, regex checks and troubleshooting specific issues. The core architecture, policy engine, scoring logic, invariant verification and frontend implementation were developed by me.

- **Bug Diagnosed and Fixed:** During Docker testing, the frontend returned an HTTP 500 error due to missing Nginx configuration directives. The `root /usr/share/nginx/html;` and `index index.html;` directives were missing from the server configuration, causing an internal redirect loop. I identified the issue through Docker logs, added the missing directives, rebuilt the frontend container and verified that the application loaded successfully with HTTP 200 at `http://localhost:3000/`.
