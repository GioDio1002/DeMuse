# DeMuse MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the DeMuse MVP vertical slice: song metadata input, search adapter stubs, normalized evidence persistence, Ollama/mock LLM analysis, report generation, and a hybrid React UI.

**Architecture:** The backend is a FastAPI app with a small service pipeline: jobs, search adapters, evidence normalization, LLM provider abstraction, report rendering, and structured logging. The frontend is a Vite React + TypeScript app that polls job status and renders an analyst-console plus creative-prompt studio. PostgreSQL is the production database target, while tests use dependency-injected database sessions and mock providers.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, PostgreSQL, pytest, httpx, structlog-style JSON logging, Node/Vite, React, TypeScript, Vitest, Testing Library, Ollama HTTP API.

---

## File Structure

```text
backend/
  pyproject.toml
  README.md
  demuse/
    __init__.py
    main.py                  FastAPI app and route registration
    config.py                Environment-backed settings
    database.py              SQLAlchemy engine/session setup
    models.py                SQLAlchemy persistence models
    schemas.py               API and report Pydantic models
    logging.py               Structured JSON logging helpers
    services/
      __init__.py
      audio.py               MVP skipped audio-analysis boundary
      evidence.py            Evidence normalization/deduping
      jobs.py                Job orchestration and status transitions
      llm.py                 Provider interface, mock provider, Ollama provider
      prompts.py             Music analysis prompt and AI music prompt generation
      reports.py             JSON/Markdown report rendering
      search.py              Adapter interface and MVP stub adapters
    tests/
      conftest.py
      test_api.py
      test_evidence.py
      test_jobs.py
      test_llm.py
      test_reports.py
frontend/
  package.json
  index.html
  tsconfig.json
  vite.config.ts
  src/
    main.tsx
    App.tsx
    api.ts
    types.ts
    styles.css
    components/
      SongForm.tsx
      JobStatus.tsx
      EvidenceColumn.tsx
      AnalysisPanel.tsx
      PromptCards.tsx
      ReportActions.tsx
    test/
      setup.ts
    __tests__/
      App.test.tsx
      SongForm.test.tsx
      PromptCards.test.tsx
.env.example
.gitignore
README.md
docker-compose.yml
```

## Task 1: Project Scaffold and Developer Commands

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `README.md`
- Create: `docker-compose.yml`
- Create: `backend/pyproject.toml`
- Create: `backend/README.md`
- Create: `backend/demuse/__init__.py`
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles.css`

- [ ] **Step 1: Create backend package metadata**

Create `backend/pyproject.toml` with:

```toml
[project]
name = "demuse-backend"
version = "0.1.0"
description = "DeMuse song analysis API"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.111.0",
  "uvicorn[standard]>=0.30.0",
  "sqlalchemy>=2.0.30",
  "psycopg[binary]>=3.1.18",
  "pydantic-settings>=2.2.1",
  "httpx>=0.27.0",
  "python-dotenv>=1.0.1"
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2.0",
  "pytest-asyncio>=0.23.7",
  "ruff>=0.5.0"
]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["demuse/tests"]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
target-version = "py312"
```

- [ ] **Step 2: Create frontend package metadata**

Create `frontend/package.json` with:

```json
{
  "name": "demuse-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "test": "vitest run",
    "test:watch": "vitest"
  },
  "dependencies": {
    "@vitejs/plugin-react": "latest",
    "vite": "latest",
    "typescript": "latest",
    "react": "latest",
    "react-dom": "latest",
    "lucide-react": "latest"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "latest",
    "@testing-library/react": "latest",
    "@testing-library/user-event": "latest",
    "jsdom": "latest",
    "vitest": "latest"
  }
}
```

- [ ] **Step 3: Add local environment files**

Create `.env.example` with:

```bash
DATABASE_URL=postgresql+psycopg://demuse:demuse@localhost:5432/demuse
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:latest
SEARCH_ADAPTER_TIMEOUT_SECONDS=4
```

Create `.gitignore` with:

```gitignore
.env
.venv/
__pycache__/
.pytest_cache/
.ruff_cache/
node_modules/
dist/
coverage/
.DS_Store
.worktrees/
```

- [ ] **Step 4: Add PostgreSQL compose file**

Create `docker-compose.yml` with:

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: demuse
      POSTGRES_USER: demuse
      POSTGRES_PASSWORD: demuse
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U demuse -d demuse"]
      interval: 5s
      timeout: 5s
      retries: 10
```

- [ ] **Step 5: Add app placeholders that compile**

Create `backend/demuse/__init__.py` as an empty file. Create `frontend/index.html`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, and `frontend/src/styles.css` with minimal Vite React content.

- [ ] **Step 6: Verify scaffold commands**

Run:

```bash
cd backend && python -m pytest
cd ../frontend && npm install && npm test -- --passWithNoTests
```

Expected: backend has no tests or passes once test files exist; frontend dependencies install and Vitest exits without project errors.

- [ ] **Step 7: Commit**

```bash
git add .
git commit -m "chore: scaffold DeMuse app"
```

## Task 2: Backend Models, Schemas, and Database Session

**Files:**
- Create: `backend/demuse/config.py`
- Create: `backend/demuse/database.py`
- Create: `backend/demuse/models.py`
- Create: `backend/demuse/schemas.py`
- Create: `backend/demuse/tests/conftest.py`
- Create: `backend/demuse/tests/test_api.py`

- [ ] **Step 1: Write failing schema/API tests**

Create `backend/demuse/tests/test_api.py` with tests that import the FastAPI app, post invalid and valid payloads, and assert `song_name` is required while optional empty fields normalize to null.

```python
from fastapi.testclient import TestClient

from demuse.main import app


def test_create_job_requires_song_name():
    client = TestClient(app)
    response = client.post("/api/analysis-jobs", json={"song_name": "   "})
    assert response.status_code == 422


def test_create_job_accepts_metadata_and_returns_job_id():
    client = TestClient(app)
    response = client.post(
        "/api/analysis-jobs",
        json={"song_name": " 晴天 ", "singer": " 周杰伦 ", "writer": ""},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "queued"
    assert payload["llm_provider"] in {"mock", "ollama"}
    assert "job_id" in payload
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_api.py -v
```

Expected: FAIL because `demuse.main` and routes do not exist yet.

- [ ] **Step 3: Implement settings, models, and schemas**

Implement `config.py`, `database.py`, `models.py`, and `schemas.py` with SQLAlchemy models for `analysis_jobs`, `evidence_items`, `analysis_reports`, and `llm_call_logs`. Use PostgreSQL-compatible SQLAlchemy definitions and Pydantic v2 request/response models.

- [ ] **Step 4: Implement minimal FastAPI route**

Create `backend/demuse/main.py` with `POST /api/analysis-jobs`, using an in-memory fallback service until Task 5 wires full persistence. It must trim fields and return queued job metadata.

- [ ] **Step 5: Run validation tests**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_api.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/demuse backend/pyproject.toml
git commit -m "feat: add backend API contracts and models"
```

## Task 3: Evidence Normalization and Search Adapters

**Files:**
- Create: `backend/demuse/services/search.py`
- Create: `backend/demuse/services/evidence.py`
- Create: `backend/demuse/services/__init__.py`
- Create: `backend/demuse/tests/test_evidence.py`

- [ ] **Step 1: Write failing normalization tests**

Create tests for deduping, confidence clamping, source attribution, and adapter failure isolation.

```python
from demuse.services.evidence import normalize_evidence_items
from demuse.services.search import ManualStubAdapter, SearchOrchestrator


def test_normalize_evidence_dedupes_content():
    raw = [
        {"source_platform": "stub", "content": "same", "evidence_type": "review", "confidence": 1.2},
        {"source_platform": "stub", "content": "same", "evidence_type": "review", "confidence": 0.9},
    ]
    normalized = normalize_evidence_items(raw)
    assert len(normalized) == 1
    assert normalized[0].confidence == 1


def test_manual_stub_adapter_returns_attributed_evidence():
    adapter = ManualStubAdapter()
    items = adapter.search(song_name="晴天", singer="周杰伦", writer=None)
    assert items
    assert all(item["source_platform"] == "manual_stub" for item in items)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_evidence.py -v
```

Expected: FAIL because services do not exist.

- [ ] **Step 3: Implement adapter interface and manual stub**

`SearchAdapter` exposes `search(song_name, singer, writer) -> list[dict]`. `ManualStubAdapter` returns deterministic evidence summarizing that platform search is stubbed, including `credits`, `background`, and `platform_metadata` evidence.

- [ ] **Step 4: Implement normalizer**

`normalize_evidence_items` returns typed evidence objects, removes duplicate normalized content, clamps confidence to `[0, 1]`, defaults metadata to `{}`, and rejects items with missing `source_platform`, `content`, or `evidence_type`.

- [ ] **Step 5: Run evidence tests**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_evidence.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/demuse/services backend/demuse/tests/test_evidence.py
git commit -m "feat: add evidence normalization and search stubs"
```

## Task 4: LLM Providers, Audio Boundary, and Report Renderer

**Files:**
- Create: `backend/demuse/services/llm.py`
- Create: `backend/demuse/services/audio.py`
- Create: `backend/demuse/services/prompts.py`
- Create: `backend/demuse/services/reports.py`
- Create: `backend/demuse/tests/test_llm.py`
- Create: `backend/demuse/tests/test_reports.py`

- [ ] **Step 1: Write failing provider and report tests**

Create tests asserting mock provider returns fixed categories, Ollama provider reports unavailable cleanly when connection fails, report JSON includes skipped audio analysis, and Markdown includes the three prompt names.

```python
import pytest

from demuse.services.audio import skipped_audio_analysis
from demuse.services.llm import MockLLMProvider
from demuse.services.reports import render_markdown_report


@pytest.mark.asyncio
async def test_mock_provider_returns_music_analysis_shape():
    provider = MockLLMProvider()
    result = await provider.analyze(song={"song_name": "Test"}, evidence=[])
    assert "music_analysis" in result
    assert "ai_music_prompts" in result
    assert set(result["ai_music_prompts"]) == {"universal", "professional", "minimal"}


def test_audio_analysis_is_skipped_in_mvp():
    payload = skipped_audio_analysis()
    assert payload["status"] == "skipped"
    assert "future_supported_inputs" in payload


def test_markdown_report_mentions_prompt_variants():
    markdown = render_markdown_report({
        "song": {"song_name": "Test", "singer": None, "writer": None},
        "evidence_summary": {"source_count": 0, "confidence": "low", "limitations": ["No evidence"]},
        "music_analysis": {"composition": [], "harmony": [], "rhythm": [], "arrangement": [], "vocal": [], "emotion": [], "beginner_explanation": []},
        "audio_analysis": skipped_audio_analysis(),
        "ai_music_prompts": {"universal": "u", "professional": "p", "minimal": "m"},
        "style_tags": []
    })
    assert "Universal" in markdown
    assert "Professional" in markdown
    assert "Minimal" in markdown
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_llm.py demuse/tests/test_reports.py -v
```

Expected: FAIL because services do not exist.

- [ ] **Step 3: Implement LLM provider interface**

Create an abstract `LLMProvider` with `analyze(song, evidence)`. Add `MockLLMProvider` with deterministic output and `OllamaLLMProvider` that calls `POST /api/chat` or `POST /api/generate`, times requests, parses JSON, and raises a typed provider error on unavailable Ollama.

- [ ] **Step 4: Implement prompt and report functions**

Create prompt builders that separate observed evidence from inferred analysis. Create `build_report_json` and `render_markdown_report` so the same report shape powers API and Markdown.

- [ ] **Step 5: Run provider/report tests**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_llm.py demuse/tests/test_reports.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/demuse/services backend/demuse/tests/test_llm.py backend/demuse/tests/test_reports.py
git commit -m "feat: add LLM providers and report rendering"
```

## Task 5: Job Pipeline, Persistence, and Observability

**Files:**
- Create: `backend/demuse/logging.py`
- Create: `backend/demuse/services/jobs.py`
- Modify: `backend/demuse/main.py`
- Create: `backend/demuse/tests/test_jobs.py`

- [ ] **Step 1: Write failing job pipeline tests**

Test `create_job -> process with mock provider -> completed report`, adapter failure producing low-confidence completion, and provider failure producing failed job with status reason.

```python
import pytest

from demuse.services.jobs import JobService
from demuse.services.llm import MockLLMProvider, LLMProviderError


class FailingProvider:
    provider = "mock"
    model = "failing"

    async def analyze(self, song, evidence):
        raise LLMProviderError("Ollama unavailable")


@pytest.mark.asyncio
async def test_job_service_completes_with_mock_provider():
    service = JobService(llm_provider=MockLLMProvider())
    job = await service.create_job(song_name="Test Song", singer="Singer", writer=None)
    await service.process_job(job.id)
    loaded = service.get_job(job.id)
    assert loaded.status == "completed"
    assert loaded.report is not None
    assert loaded.report["audio_analysis"]["status"] == "skipped"


@pytest.mark.asyncio
async def test_job_service_fails_cleanly_when_provider_fails():
    service = JobService(llm_provider=FailingProvider())
    job = await service.create_job(song_name="Test Song", singer=None, writer=None)
    await service.process_job(job.id)
    loaded = service.get_job(job.id)
    assert loaded.status == "failed"
    assert "Ollama unavailable" in loaded.status_reason
```

- [ ] **Step 2: Run job tests to verify they fail**

Run:

```bash
cd backend && python -m pytest demuse/tests/test_jobs.py -v
```

Expected: FAIL because `JobService` does not exist.

- [ ] **Step 3: Implement structured logging**

Add a `log_event(event, **fields)` helper that prints JSON lines with `event`, `job_id`, `stage`, `llm_provider`, `llm_model`, `latency_ms`, `evidence_count`, and `error_message` when present.

- [ ] **Step 4: Implement job orchestration**

`JobService` creates queued jobs, transitions to running/completed/failed, invokes search, normalizer, audio boundary, provider, and report renderer, and records events matching the spec.

- [ ] **Step 5: Wire FastAPI routes to JobService**

Implement:

```text
POST /api/analysis-jobs
GET /api/analysis-jobs/{job_id}
GET /api/analysis-jobs/{job_id}/report.json
GET /api/analysis-jobs/{job_id}/report.md
```

Use FastAPI `BackgroundTasks` for async job execution. Use mock provider when `LLM_PROVIDER=mock`, otherwise Ollama.

- [ ] **Step 6: Run backend suite**

Run:

```bash
cd backend && python -m pytest -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/demuse backend/demuse/tests
git commit -m "feat: add job pipeline and observability"
```

## Task 6: React Hybrid UI

**Files:**
- Create: `frontend/src/types.ts`
- Create: `frontend/src/api.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`
- Create: `frontend/src/components/SongForm.tsx`
- Create: `frontend/src/components/JobStatus.tsx`
- Create: `frontend/src/components/EvidenceColumn.tsx`
- Create: `frontend/src/components/AnalysisPanel.tsx`
- Create: `frontend/src/components/PromptCards.tsx`
- Create: `frontend/src/components/ReportActions.tsx`
- Create: `frontend/src/test/setup.ts`
- Create: `frontend/src/__tests__/SongForm.test.tsx`
- Create: `frontend/src/__tests__/PromptCards.test.tsx`
- Create: `frontend/src/__tests__/App.test.tsx`

- [ ] **Step 1: Write failing frontend tests**

Create tests for required song name validation, prompt copy button rendering, and completed report sections.

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SongForm } from "../components/SongForm";

it("requires a song name before submit", async () => {
  const onSubmit = vi.fn();
  render(<SongForm onSubmit={onSubmit} disabled={false} />);
  await userEvent.click(screen.getByRole("button", { name: /analyze/i }));
  expect(onSubmit).not.toHaveBeenCalled();
  expect(screen.getByText(/song name is required/i)).toBeInTheDocument();
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
cd frontend && npm test
```

Expected: FAIL because components do not exist.

- [ ] **Step 3: Implement API and types**

Create TypeScript types that mirror backend responses. Implement API helpers for create job, get job, get Markdown report, and get JSON report.

- [ ] **Step 4: Implement hybrid layout components**

Create the top input/status area, left evidence column, center analysis panel, and right prompt cards. The UI must be deterministic React/CSS and not call image generation at runtime.

- [ ] **Step 5: Implement elegant CSS direction**

Use an editorial music-studio visual language: custom CSS variables, strong typography, warm dark ink/ivory or similar palette, layered card surfaces, and responsive columns that collapse on mobile.

- [ ] **Step 6: Run frontend tests and build**

Run:

```bash
cd frontend && npm test && npm run build
```

Expected: PASS and production build succeeds.

- [ ] **Step 7: Commit**

```bash
git add frontend
git commit -m "feat: add hybrid React analysis UI"
```

## Task 7: Integration Docs and End-to-End Smoke

**Files:**
- Modify: `README.md`
- Modify: `backend/README.md`
- Modify: `.env.example`
- Create: `docs/local-smoke.md`

- [ ] **Step 1: Document setup and local commands**

Update README with backend install, frontend install, PostgreSQL start, Ollama requirement, mock provider mode, and smoke commands.

- [ ] **Step 2: Add local smoke guide**

Create `docs/local-smoke.md` with:

```text
1. docker compose up -d postgres
2. cd backend && LLM_PROVIDER=mock uvicorn demuse.main:app --reload --port 8000
3. POST /api/analysis-jobs with song metadata
4. GET /api/analysis-jobs/{job_id}
5. Confirm audio_analysis.status is skipped
6. cd frontend && npm run dev
7. Open the UI shell for inspection; direct submit requires same-origin /api routing or a Vite proxy
```

- [ ] **Step 3: Run full validation**

Run:

```bash
cd backend && python -m pytest -v
cd ../frontend && npm test && npm run build
```

Expected: PASS.

- [ ] **Step 4: Run optional Ollama smoke if server is reachable**

Run:

```bash
curl -sS http://localhost:11434/api/tags
```

If reachable, start backend with `LLM_PROVIDER=ollama` and submit one job. Expected: job completes or fails with a clear provider error, not a crash.

- [ ] **Step 5: Commit**

```bash
git add README.md backend/README.md docs/local-smoke.md .env.example
git commit -m "docs: add local smoke instructions"
```

## Final Review

- [ ] Run `git status --short` and ensure no accidental files are left untracked.
- [ ] Run backend tests.
- [ ] Run frontend tests and build.
- [ ] Request final code review across the full feature branch.
- [ ] Merge verified feature work back to `main` locally.
- [ ] Create public GitHub repository `DeMuse` under `GioDio1002` using Brave Browser if required.
- [ ] Add MIT license, push `main`, and verify repository is public.
