# AI Agent Fintech Security and Insights Platform

Starter implementation for a UPI-like mobile payment safety platform with:

- fraud risk scoring and explainable alerts
- personal finance assistant endpoint
- business intelligence RAG-ready ingestion/query endpoints

## Repo Structure

- `mobile/` Expo React Native app
  - `screens/`, `components/`, `services/`, `utils/`, `config/`
- `backend/` FastAPI app
  - `app/api` route and dependency modules
  - `app/agents` fraud, finance, business intelligence agents
  - `app/services` orchestrator and transaction state-machine services
  - `app/models` request/response schemas
  - `app/core` settings and core config
  - `app/db` Neon/PostgreSQL integration placeholder
  - `app/utils` shared backend utilities (UPI parser/classifier)
- `scripts/` automation and maintenance scripts
- `docker/` Docker and deployment assets

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Docs:

- OpenAPI: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`

### Mobile

```bash
cd mobile
npm install
npm run start
```

## API Endpoints

- `POST /api/v1/fraud/evaluate`
- `POST /api/v1/assistant/finance`
- `POST /api/v1/business/ingest`
- `POST /api/v1/business/query`
- `POST /api/v1/transactions/scan`
- `POST /api/v1/transactions`
- `POST /api/v1/transactions/{transaction_id}/confirm`
- `GET /api/v1/transactions/{transaction_id}`

## Notes

- Business RAG uses pgvector when `DATABASE_URL` is configured; otherwise it falls back to in-memory mode for local dev.
- Transaction APIs now persist to Neon PostgreSQL (transactions, risk events, decisions, idempotency). Add auth, rate limits, encryption, and audit logging before production use.

## Neon + pgvector Setup

1. Set `DATABASE_URL` in `backend/.env` using Neon connection string with `sslmode=require`.
2. Install dependencies from `backend/requirements.txt`.
3. Start API. On startup, app runs `CREATE EXTENSION IF NOT EXISTS vector` and creates `business_doc_vectors` table.
4. Use business endpoints for ingestion/query; they use pgvector when DB is configured.

