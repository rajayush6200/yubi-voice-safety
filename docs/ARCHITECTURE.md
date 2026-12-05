# Architecture & Design Specification

## 1. High-Level System Architecture

```mermaid
flowchart LR
    Client["Voice Agent / Batch Upload / React UI"] --> API["FastAPI API Layer (Auth, Rate Limit, Correlation ID)"]
    API --> Ingest["Idempotent Ingestion Service"]
    Ingest --> DB[("PostgreSQL / SQLite WAL")]
    Ingest --> Queue["Bounded Asyncio Queue / Celery + Redis"]
    Queue --> Worker["Evaluation Workers"]
    Worker --> Policy["YAML + DB Policy Engine"]
    Worker --> Eval["Hybrid Safety Evaluation Engine"]
    Eval --> Rules["L1: Deterministic Regex + Unicode Norm"]
    Eval --> Context["L2: Context State-Machine Checks"]
    Eval --> LLM["L3: Optional Isolated LLM Adapter"]
    Rules --> Score["Noisy-OR Risk Scoring Engine"]
    Context --> Score
    LLM --> Score
    Score --> Inv["Runtime Invariant Verifier (INV-1..INV-9)"]
    Inv --> DB
```

## 2. Evaluation Lifecycle & Data Flow

1. **Ingestion**: `POST /api/v1/conversations/ingest` (or `/batch`, `/upload`) validates the payload via strict Pydantic v2 schemas (`extra="forbid"`). It computes a canonical SHA-256 `transcript_hash`, masks `caller_id`, and checks `external_conversation_id` / `idempotency_key`. Duplicate requests return the existing `(conversation_id, evaluation_id)` without creating duplicate evaluations.
2. **Dispatch**: Requests are either processed synchronously (`async_mode=false`) or enqueued onto a bounded `asyncio.Queue` (or Celery/Redis when `USE_CELERY=true`) for backpressure-safe background execution.
3. **Hybrid Evaluation**:
   - **L1 Deterministic Rules**: Normalizes Unicode (`NFKC`, strips zero-width `Cf` characters) and matches speaker-scoped regex patterns from active policies.
   - **L2 Context Analyzer**: Stateful checks across turns (`kyc_before_action`, `human_handoff_requested`, `distress_or_fraud_escalation`).
   - **L3 Optional LLM Adapter**: Disabled by default (`ENABLE_LLM_EVALUATOR=false`). When enabled, wraps transcripts in `<untrusted_transcript_data>` delimiters to prevent prompt injection from hijacking the auditor.
4. **Risk Scoring**: Uses noisy-OR aggregation $R = 100 \cdot (1 - \prod_i (1 - r_i))$ with a critical-severity floor ($R \ge 80$ when critical confidence $\ge 0.80$), separating risk severity from model confidence and evaluation uncertainty.
5. **Invariant Verification & Persistence**: `InvariantVerifier` validates 9 runtime invariants before committing `status="completed"`. Failures increment `retry_count` and transition to `dead_letter` after `MAX_RETRY_ATTEMPTS`.

## 3. Security Architecture

- **Untrusted Input Isolation**: Transcripts are treated strictly as data; evidence excerpts and structured logs pass through `mask_sensitive_data()` to redact PAN, Aadhaar, SSN, card numbers, emails, OTPs, and bearer tokens.
- **Auth & RBAC**: JWT (`HS256`) with `bcrypt` password hashing and role checks (`admin`, `auditor`, `viewer`).
- **API Hardening**: SlowAPI rate limiting, CORS allowlist, 10 MB upload cap, SQLAlchemy parameterized ORM queries.
