# Local Smoke Test

This flow verifies the MVP integration without requiring a live LLM model. It starts PostgreSQL, runs the backend with the deterministic mock provider, submits one analysis job, confirms the MVP audio-analysis boundary is skipped, and starts the frontend.

## 0. Prerequisites

From the repository root, install dependencies and create a local env file:

```bash
cp .env.example .env
cd backend
python -m pip install -e '.[dev]'
cd ../frontend
npm install
cd ..
```

## 1. Start PostgreSQL

From the repository root:

```bash
docker compose up -d postgres
```

## 2. Start Backend With Mock Provider

In a second terminal:

```bash
cd backend
LLM_PROVIDER=mock uvicorn demuse.main:app --reload --port 8000
```

The backend initializes MVP SQLAlchemy tables with its local `create_all` bootstrap when the job service starts.

## 3. Create an Analysis Job

In another terminal, submit song metadata directly to the backend and capture the returned ID:

```bash
JOB_ID=$(curl -sS -X POST http://localhost:8000/api/analysis-jobs \
  -H 'Content-Type: application/json' \
  -d '{"song_name":"Blue in Green","singer":"Miles Davis","writer":"Bill Evans"}' \
  | python -c 'import json,sys; print(json.load(sys.stdin)["job_id"])')
echo "$JOB_ID"
```

Expected POST response shape before ID extraction:

```json
{
  "job_id": "<uuid>",
  "status": "queued",
  "llm_provider": "mock",
  "llm_model": "deterministic-mock",
  "song_name": "Blue in Green",
  "singer": "Miles Davis",
  "writer": "Bill Evans"
}
```

## 4. Fetch Job Status

Use the captured `JOB_ID`:

```bash
curl -sS "http://localhost:8000/api/analysis-jobs/$JOB_ID"
```

If the first response is still `queued` or `running`, retry the same GET after a moment.

## 5. Confirm Audio Analysis Is Skipped

The completed response should include:

```json
{
  "status": "completed",
  "report_available": true,
  "report": {
    "audio_analysis": {
      "status": "skipped"
    }
  }
}
```

The important MVP assertion is that `audio_analysis.status` is `skipped`.

## 6. Start Frontend

In a separate terminal:

```bash
cd frontend
npm run dev
```

Open the Vite URL shown in the terminal to inspect the UI shell.

Important: frontend API calls use relative `/api` paths. The current Vite config has no proxy, so submitting from `http://localhost:5173` is not a supported smoke path yet. Use the backend-direct curl flow above for end-to-end API validation. Running the Vite UI against the backend requires same-origin routing for `/api` or adding a local proxy in Vite.

## 7. Full Validation Commands

Backend:

```bash
cd backend
python -m pytest -v
```

Frontend:

```bash
cd frontend
npm test
npm run build
```

## Optional Ollama Smoke

Check if Ollama is reachable:

```bash
curl -sS http://localhost:11434/api/tags
```

If reachable and no local backend conflict makes it unsafe, start the backend with Ollama:

```bash
cd backend
LLM_PROVIDER=ollama uvicorn demuse.main:app --reload --port 8000
```

Then submit the same POST request. Expected outcome: the job completes, or it fails with a clear provider error recorded in job status; the backend should not crash.
