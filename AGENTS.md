# AGENTS.md

## Project Overview
- DeMuse is a song-analysis SaaS MVP with a Python FastAPI backend and React + TypeScript frontend.
- Backend flow: song input -> search stubs/adapters -> normalized evidence -> LLM analysis -> JSON/Markdown reports.
- Frontend flow: metadata form -> job status -> evidence board -> structured analysis -> three AI music prompt outputs.
- Librosa/audio extraction is intentionally not mandatory in the MVP; keep the schema/API ready for future audio inputs.

## Repository Rules
- Read this file before making changes in this repository.
- Prefer minimal, targeted edits; avoid broad rewrites unless the task requires them.
- When discussing graph creation, use ASCII diagrams only.
- When discussing SQL, assume PostgreSQL syntax and behavior.
- Do not introduce new dependencies unless they are necessary and justified.

## Setup
- Backend uses Python 3.12 from `backend/pyproject.toml`.
- Frontend uses Vite, React, TypeScript, and Vitest from `frontend/package.json`.
- Default production-like database URL is PostgreSQL in `.env.example`.
- Local activation may use SQLite in `.env` when Docker/PostgreSQL is unavailable:

```bash
DATABASE_URL=sqlite:///./demuse-local.db
LLM_PROVIDER=mock
```

- Use `LLM_PROVIDER=mock` for fast deterministic local UI checks.
- Use `LLM_PROVIDER=ollama` only when Ollama is responsive enough for the full prompt; `OLLAMA_TIMEOUT_SECONDS` controls the timeout.

## Development Workflow
- Start backend:

```bash
cd backend
source .venv/bin/activate
python -m uvicorn demuse.main:app --reload --host 127.0.0.1 --port 8000
```

- Start frontend:

```bash
cd frontend
npm run dev -- --host 127.0.0.1
```

- Open the app at `http://127.0.0.1:5173/`.
- Vite proxies `/api` to `http://localhost:8000`; keep FastAPI running while using the UI.
- If PostgreSQL is needed and Docker is running:

```bash
docker compose up -d postgres
```

## Code Rules
- Keep backend API contracts explicit and Pydantic-typed.
- Keep SQLAlchemy model names aligned with the approved PostgreSQL contract, especially `job_id`, `source_url`, `report_json`, `report_markdown`, `request_hash`, `response_status`, and `latency_ms`.
- Preserve structured JSON logging through `demuse.logging.log_event` for job, search, LLM, and report stages.
- Search adapters must isolate failures and enforce adapter timeouts.
- LLM providers must validate report fragments before they enter persisted reports.
- Frontend API calls should go through `frontend/src/api.ts` and use typed data from `frontend/src/types.ts`.
- Update docs when behavior, configuration, local setup, or public API semantics change.

## Validation Before Completion
- Backend validation:

```bash
cd backend
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check demuse
```

- Frontend validation:

```bash
cd frontend
npm test
npm run build
```

- Repository hygiene:

```bash
git diff --check
git status --short
```

- For UI-affecting changes, verify the browser path at `http://127.0.0.1:5173/` when practical.
- Report any validation command that could not be run and why.

## File And Architecture Notes
- Backend entry point: `backend/demuse/main.py`.
- Backend settings: `backend/demuse/config.py`.
- Persistence models: `backend/demuse/models.py`.
- Job orchestration: `backend/demuse/services/jobs.py`.
- Search adapters and timeout boundary: `backend/demuse/services/search.py`.
- LLM providers and validation boundary: `backend/demuse/services/llm.py`.
- Frontend app shell: `frontend/src/App.tsx`.
- Frontend styles: `frontend/src/styles.css`.
- Local smoke guide: `docs/local-smoke.md`.
