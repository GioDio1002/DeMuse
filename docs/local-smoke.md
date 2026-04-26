# Local Smoke Test

This flow verifies the MVP integration without requiring a live LLM model. It starts PostgreSQL, runs the backend with the deterministic mock provider, submits one analysis job, confirms the MVP audio-analysis boundary is skipped, and starts the frontend.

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

In another terminal, submit song metadata directly to the backend:

```bash
curl -sS -X POST http://localhost:8000/api/analysis-jobs \
  -H 'Content-Type: application/json' \
  -d '{"song_name":"Blue in Green","singer":"Miles Davis","writer":"Bill Evans"}'
```

Expected shape:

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

Replace `<job_id>` with the ID returned by the POST request:

```bash
curl -sS http://localhost:8000/api/analysis-jobs/<job_id>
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

Open the Vite URL shown in the terminal and submit the same song.

Frontend API calls use relative `/api` paths. The current Vite config has no proxy, so backend-direct curl smoke testing should use `http://localhost:8000`. Running the Vite UI against the backend requires same-origin routing for `/api` or adding a local proxy in Vite.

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
