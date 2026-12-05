# Yubi Voice Safety & Invariant Verification Framework

**Problem 4 – AI Voice Agent Safety & Invariant Verification**

A production-grade safety validation, policy enforcement, and invariant verification framework designed to continuously audit autonomous voice agents operating at a scale of **100,000 daily calls** (~1.16 calls/sec average).

---

## Key Features

- **Idempotent Conversation Ingestion**: Single JSON, batch (up to 500), and `.json` file upload endpoints with strict Pydantic v2 validation, SHA-256 transcript hashing, correlation IDs, and race-safe duplicate detection.
- **Hybrid Multi-Layer Evaluation Engine**:
  1. **Deterministic Rule Engine**: Unicode-normalized (`NFKC` + zero-width stripping) speaker-scoped regex matching for PII/credential leaks, prompt injection, jailbreaks, coercive collection, and hallucinations.
  2. **Context-Aware State Analyzer**: Verifies KYC/OTP completion before sensitive account actions (`POL-ACT-001`), human handoff fulfillment (`POL-ESC-001`), and fraud/distress escalation (`POL-ESC-002`).
  3. **Optional Isolated LLM Adapter**: Disabled by default; wraps transcripts in `<untrusted_transcript_data>` boundaries when enabled.
- **Configurable Versioned Policy Engine**: 12 YAML-defined policies synced to SQL with runtime activation/severity toggles and deterministic `policy_version` fingerprinting.
- **Mathematical Risk Scoring**: Noisy-OR risk aggregation separating **Violation Detection**, **Risk Severity**, **Model Confidence**, and **Evaluation Uncertainty**.
- **Runtime Invariant Verification**: Enforces 9 non-negotiable invariants on every evaluation (unique IDs, zero duplicate evaluations, policy traceability, critical violation preservation, bounded scores, auditable status).
- **Enterprise React Dashboard**: Real-time KPIs, Recharts violation/risk breakdowns, transcript turn-by-turn inspection, policy configuration, and JSON/CSV audit report exports.

---

## Technology Stack

- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, SlowAPI, Structlog
- **Database**: PostgreSQL 16 (Docker/Prod) & SQLite WAL (local/testing)
- **Async Processing**: Bounded `asyncio.Queue` worker pool + optional Celery & Redis
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts
- **Testing**: Pytest, Hypothesis (property-based), FastAPI TestClient

---

## Repository Structure

```text
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
├── .env.example
├── src/                        # Unified CLI & app entrypoint
├── tests/                      # Root invariant & property-based test suite
├── backend/
│   ├── app/
│   │   ├── api/                # Auth, conversations, policies, analytics routes
│   │   ├── core/               # Config, JWT/bcrypt security, masked structlog
│   │   ├── database/           # SQLAlchemy engine & session management
│   │   ├── evaluation/         # Hybrid safety engine & optional LLM adapter
│   │   ├── invariants/         # Runtime invariant verifier
│   │   ├── models/             # ORM entities & relational constraints
│   │   ├── policies/           # YAML definitions & versioned loader
│   │   ├── schemas/            # Strict Pydantic v2 schemas
│   │   ├── scoring/            # Noisy-OR risk & uncertainty engine
│   │   ├── services/           # Ingestion, evaluation lifecycle, analytics
│   │   └── workers/            # Bounded asyncio pool & Celery app
│   ├── tests/                  # Unit, integration, edge & adversarial tests
│   └── requirements.txt        # Pinned Python dependencies
├── frontend/                   # React + TypeScript + Vite + Tailwind UI
├── benchmarks/                 # Reproducible throughput & latency benchmarks
├── sample_data/                # 12 realistic safe, unsafe & adversarial calls
└── docs/                       # Architecture & design documentation
```

---

## One-Command Execution

### Option 1: Docker Compose (Recommended)
```bash
docker compose up --build
```
- **Frontend Dashboard**: `http://localhost:3000`
- **Backend API & Swagger Docs**: `http://localhost:8000/docs`

### Option 2: Local Development (Without Docker)
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
python -m src.cli seed --file sample_data/sample_conversations.json
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```
In a second terminal:
```bash
cd frontend && npm install && npm run dev
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/token` | Issue JWT access token |
| `POST` | `/api/v1/conversations/ingest` | Ingest & evaluate a single transcript |
| `POST` | `/api/v1/conversations/batch` | Batch ingest up to 500 transcripts |
| `POST` | `/api/v1/conversations/upload` | Upload `.json` transcript batch |
| `GET` | `/api/v1/conversations` | Search, filter & paginate evaluations |
| `GET` | `/api/v1/conversations/{id}` | Inspect transcript, violations & invariants |
| `POST` | `/api/v1/evaluations/{id}/retry` | Retry failed/dead-letter evaluation |
| `GET/POST/PATCH` | `/api/v1/policies` | List, create, toggle or re-weight policies |
| `GET` | `/api/v1/analytics/dashboard` | Aggregated KPIs & distributions |
| `GET` | `/api/v1/reports/export?format=json\|csv` | Export compliance audit report |

---

## Running Tests & Benchmarks

```bash
# Run all unit, integration, edge, adversarial, concurrency & Hypothesis tests
pytest

# Run empirical performance benchmarks across 100 to 10,000 conversations
python -m benchmarks.run_benchmarks
```
