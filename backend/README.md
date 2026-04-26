# DeMuse Backend

FastAPI service for DeMuse song analysis and AI music prompt generation.

## Development Setup

Create a virtual environment and install the backend package with development dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

The backend targets PostgreSQL. From the repository root, start the local database with Docker Compose:

```bash
docker compose up -d postgres
```

Copy the root environment file before running the app:

```bash
cp .env.example .env
```

The MVP uses SQLAlchemy storage and initializes tables through the app's local `create_all` bootstrap when the job service starts.

## Run Locally

Mock provider mode is the safest local smoke path because it does not require a live LLM server:

```bash
LLM_PROVIDER=mock uvicorn demuse.main:app --reload --port 8000
```

Default Ollama mode requires a reachable Ollama server and the configured model:

```bash
LLM_PROVIDER=ollama \
OLLAMA_BASE_URL=http://localhost:11434 \
OLLAMA_MODEL=llama3:latest \
uvicorn demuse.main:app --reload --port 8000
```

Check whether Ollama is reachable:

```bash
curl -sS http://localhost:11434/api/tags
```

## API Smoke

Create a job and capture the returned ID:

```bash
JOB_ID=$(curl -sS -X POST http://localhost:8000/api/analysis-jobs \
  -H 'Content-Type: application/json' \
  -d '{"song_name":"Blue in Green","singer":"Miles Davis","writer":"Bill Evans"}' \
  | python -c 'import json,sys; print(json.load(sys.stdin)["job_id"])')
```

Fetch job status:

```bash
curl -sS "http://localhost:8000/api/analysis-jobs/$JOB_ID"
```

For the MVP, completed reports should include `report.audio_analysis.status` equal to `skipped`.

## Validation

```bash
python -m pytest -v
```

For the full local end-to-end flow, see `../docs/local-smoke.md`.
