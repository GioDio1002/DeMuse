# DeMuse

DeMuse is a greenfield SaaS MVP for song analysis and AI music prompt generation.

## Stack

- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, PostgreSQL
- Frontend: Vite, React, TypeScript, Vitest
- LLM: Ollama by default, with a deterministic mock provider for local smoke tests and CI-style checks

## Local Setup

Start PostgreSQL with Docker Compose:

```bash
docker compose up -d postgres
```

Configure environment:

```bash
cp .env.example .env
```

Install and start the backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
LLM_PROVIDER=mock uvicorn demuse.main:app --reload --port 8000
```

Install and start the frontend:

```bash
cd frontend
npm install
npm run dev
```

The frontend uses relative `/api` request paths. The current Vite config does not define a backend proxy, so use backend-direct curl commands for API smoke testing at `http://localhost:8000`. If serving the UI separately through Vite, same-origin API calls require a proxy or a deployment layer that routes `/api` to the FastAPI backend.

## LLM Providers

Default local configuration uses Ollama:

```bash
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:latest
```

Run Ollama locally before using the default provider, and make sure `llama3:latest` is available in `ollama list`. For deterministic local smoke tests without a live model, run the backend with:

```bash
LLM_PROVIDER=mock uvicorn demuse.main:app --reload --port 8000
```

## Smoke Test

See [docs/local-smoke.md](docs/local-smoke.md) for the concrete end-to-end local smoke flow. The short backend-direct API check is:

```bash
JOB_ID=$(curl -sS -X POST http://localhost:8000/api/analysis-jobs \
  -H 'Content-Type: application/json' \
  -d '{"song_name":"Blue in Green","singer":"Miles Davis","writer":"Bill Evans"}' \
  | python -c 'import json,sys; print(json.load(sys.stdin)["job_id"])')

curl -sS "http://localhost:8000/api/analysis-jobs/$JOB_ID"
```

Confirm the completed response includes `report.audio_analysis.status` equal to `skipped`.

## Validation Commands

Run backend validation:

```bash
cd backend
python -m pytest -v
```

Run frontend validation:

```bash
cd frontend
npm test
npm run build
```

## Developer Commands

```bash
docker compose up -d postgres
cd backend && LLM_PROVIDER=mock uvicorn demuse.main:app --reload --port 8000
cd frontend && npm run dev
cd backend && python -m pytest -v
cd frontend && npm test && npm run build
```
