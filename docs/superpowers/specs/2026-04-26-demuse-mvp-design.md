# DeMuse MVP Design: Song Analysis + AI Music Prompt Generator

Date: 2026-04-26
Status: Approved for implementation planning
Scope: MVP vertical slice

## Goal

Build a SaaS-style web app with a Python backend and React + TypeScript frontend that takes song metadata, collects normalized music evidence, produces structured music analysis, and generates three AI music prompts.

The MVP ships without mandatory Librosa audio extraction. The API and report schema must still reserve a clean audio-analysis boundary so Librosa can be added later without changing the product contract.

## Non-Goals

- No mandatory audio upload or audio download flow in MVP.
- No production-grade crawling of every music platform in MVP.
- No dependency on paid LLM API keys for the default path.
- No runtime dependency on image generation for the frontend.
- No user account, billing, or team management in MVP.

## Core Product Flow

```text
User enters song metadata
  |
  v
Create analysis job
  |
  v
Search adapters collect candidate evidence
  |
  v
Normalizer cleans and dedupes evidence
  |
  v
Ollama analyzes song using normalized evidence
  |
  v
Prompt generator produces 3 prompt versions
  |
  v
User views evidence cards, music analysis, reports, and prompts
```

The first vertical slice is:

```text
song input
  -> multi-source search stubs/adapters
  -> normalized evidence store
  -> LLM music analysis
  -> 3 prompt outputs
  -> markdown/json report
  -> basic API + React UI
```

## Architecture

```text
React + TypeScript UI
  |
  | POST /api/analysis-jobs
  | GET  /api/analysis-jobs/{job_id}
  | GET  /api/analysis-jobs/{job_id}/report.md
  | GET  /api/analysis-jobs/{job_id}/report.json
  v
FastAPI Backend
  |
  +--> Job Service
  |      creates jobs, tracks status, writes audit logs
  |
  +--> Search Orchestrator
  |      runs platform adapters/stubs with timeouts and per-source errors
  |
  +--> Evidence Normalizer
  |      dedupes, scores confidence, keeps source attribution
  |
  +--> Analysis Orchestrator
  |      builds structured analysis prompt and calls LLM provider
  |
  +--> LLM Provider Interface
  |      default: Ollama llama3:latest
  |      test: mock provider
  |      optional: OpenAI-compatible DeepSeek provider
  |
  +--> Prompt Generator
  |      universal, professional, minimal prompt variants
  |
  +--> Report Renderer
  |      JSON report and Markdown report
  |
  +--> Audio Analysis Interface
         MVP: skipped status
         future: Librosa backend implementation
  |
  v
PostgreSQL
  |
  +--> analysis_jobs
  +--> evidence_items
  +--> analysis_reports
  +--> llm_call_logs
```

Runtime model for MVP:

```text
API creates job
  |
  v
Backend processes pipeline in a background task
  |
  v
Frontend polls job status
```

This keeps the implementation simple while preserving a future queue boundary.

## LLM Provider Strategy

Default provider: Ollama on `http://localhost:11434`.

Available local models observed during design:

- `llama3:latest`: default analysis model.
- `gemma3:4b`: cheaper/fast smoke-test model.
- `llama3.2-vision:11b`: reserved for future visual workflows, not required for MVP.

Provider modes:

```text
ollama
  default local provider, no API key required

mock
  deterministic provider for tests and development without model calls

openai_compatible
  optional future provider for DeepSeek or OpenAI-compatible APIs
```

The backend must not hard-code Ollama throughout the pipeline. It should call an internal provider interface so the provider can be swapped by configuration.

## Data Model

All SQL should target PostgreSQL.

```sql
CREATE TABLE analysis_jobs (
  id uuid PRIMARY KEY,
  song_name text NOT NULL,
  singer text,
  writer text,
  status text NOT NULL,
  status_reason text,
  llm_provider text NOT NULL,
  llm_model text NOT NULL,
  created_at timestamptz NOT NULL,
  updated_at timestamptz NOT NULL
);

CREATE TABLE evidence_items (
  id uuid PRIMARY KEY,
  job_id uuid NOT NULL REFERENCES analysis_jobs(id),
  source_platform text NOT NULL,
  source_url text,
  title text,
  content text NOT NULL,
  evidence_type text NOT NULL,
  confidence numeric NOT NULL,
  metadata jsonb NOT NULL,
  created_at timestamptz NOT NULL
);

CREATE TABLE analysis_reports (
  id uuid PRIMARY KEY,
  job_id uuid NOT NULL REFERENCES analysis_jobs(id),
  report_json jsonb NOT NULL,
  report_markdown text NOT NULL,
  audio_analysis jsonb NOT NULL,
  created_at timestamptz NOT NULL
);

CREATE TABLE llm_call_logs (
  id uuid PRIMARY KEY,
  job_id uuid NOT NULL REFERENCES analysis_jobs(id),
  provider text NOT NULL,
  model text NOT NULL,
  request_hash text NOT NULL,
  response_status text NOT NULL,
  latency_ms integer,
  error_message text,
  created_at timestamptz NOT NULL
);
```

Status values:

```text
queued
running
completed
failed
```

Evidence types:

```text
lyrics
credits
review
background
platform_metadata
manual_stub
```

## API Contract

### Create Analysis Job

```http
POST /api/analysis-jobs
Content-Type: application/json
```

Request:

```json
{
  "song_name": "晴天",
  "singer": "周杰伦",
  "writer": "周杰伦"
}
```

Response:

```json
{
  "job_id": "uuid",
  "status": "queued",
  "llm_provider": "ollama",
  "llm_model": "llama3:latest"
}
```

Validation rules:

- `song_name` is required and trimmed.
- `singer` and `writer` are optional and trimmed.
- Empty strings become null except `song_name`.
- Field lengths are capped to prevent prompt/log bloat.

### Get Job

```http
GET /api/analysis-jobs/{job_id}
```

Response before completion:

```json
{
  "job_id": "uuid",
  "status": "running",
  "status_reason": "normalizing evidence",
  "report_available": false
}
```

Response after completion:

```json
{
  "job_id": "uuid",
  "status": "completed",
  "status_reason": null,
  "report_available": true,
  "report": {
    "song": {
      "song_name": "晴天",
      "singer": "周杰伦",
      "writer": "周杰伦"
    },
    "evidence_summary": {
      "source_count": 3,
      "confidence": "medium",
      "limitations": []
    },
    "music_analysis": {
      "composition": [],
      "harmony": [],
      "rhythm": [],
      "arrangement": [],
      "vocal": [],
      "emotion": [],
      "beginner_explanation": []
    },
    "audio_analysis": {
      "status": "skipped",
      "reason": "audio upload or source URL not provided in MVP",
      "future_supported_inputs": ["uploaded_audio_file", "local_audio_path", "approved_source_url"]
    },
    "ai_music_prompts": {
      "universal": "",
      "professional": "",
      "minimal": ""
    },
    "style_tags": []
  }
}
```

### Get Reports

```http
GET /api/analysis-jobs/{job_id}/report.json
GET /api/analysis-jobs/{job_id}/report.md
```

The JSON report is the canonical machine-readable artifact. The Markdown report is the user-copyable artifact.

## Audio Analysis Boundary

The MVP does not require Librosa at runtime. Every report still includes `audio_analysis`.

MVP response when audio is absent:

```json
{
  "status": "skipped",
  "reason": "audio upload or source URL not provided in MVP",
  "future_supported_inputs": ["uploaded_audio_file", "local_audio_path", "approved_source_url"]
}
```

Future Librosa flow:

```text
User uploads or provides approved audio
  |
  v
Audio Analysis Interface validates input
  |
  v
Librosa extracts BPM, key estimate, onset/rhythm features, spectral profile
  |
  v
Objective audio features merge into LLM analysis context
  |
  v
audio_analysis.status = completed
```

## Search and Evidence Strategy

MVP search should use adapters with a stable interface. Some adapters may be stubs at first.

Adapter output shape:

```json
{
  "source_platform": "genius",
  "source_url": "https://example.com/song",
  "title": "source title",
  "content": "source text",
  "evidence_type": "review",
  "confidence": 0.75,
  "metadata": {}
}
```

Target platforms for future adapters:

```text
QQ Music
NetEase Cloud Music
Kugou
Migu
Bilibili music/wiki pages
Douban Music
Spotify
Genius
AllMusic
```

MVP adapter behavior:

- Each adapter has an independent timeout.
- Failed adapters produce structured warnings, not process-wide failure.
- The normalizer dedupes near-identical content.
- Every persisted evidence item must include `source_platform` and `evidence_type`.
- If no source evidence is found, the system can still generate a report, but confidence must be low and limitations must explicitly say evidence was unavailable.

## LLM Analysis Output

The LLM should produce structured analysis in fixed categories:

```text
composition
harmony
rhythm
arrangement
vocal
emotion
beginner_explanation
```

Report honesty rule:

```text
Observed evidence and inferred music analysis must be separated.
```

The report should avoid implying direct audio-derived certainty when no audio analysis was performed.

## AI Music Prompt Output

Generate three prompt variants:

```text
universal
  balanced prompt for Suno, Udio, and similar tools

professional
  detailed prompt with structure, instrumentation, harmony, rhythm, vocal direction, and production notes

minimal
  short prompt for fast demo generation
```

Each prompt should include as much as available from:

```text
genre
BPM estimate or inferred tempo descriptor
key or tonal color when known
instrument list
chord/progression reference when evidence supports it
melody style
emotion
song structure
vocal style
special techniques
```

If a field is inferred rather than evidence-backed, the analysis report should make that clear.

## Frontend Design

Frontend style: hybrid analyst console plus creative music studio.

Layout:

```text
Top
  song input + job status

Left column
  evidence/source cards
  confidence labels
  source limitations

Center
  structured music analysis
  composition / harmony / rhythm / arrangement / vocal / emotion

Right column
  3 AI music prompt cards
  universal / professional / minimal
  copy buttons
  style tag library
```

Visual direction:

- Elegant, music-editorial feel rather than default SaaS dashboard.
- Use rich typography, a restrained color system, and card surfaces that distinguish evidence from generated interpretation.
- Use GPT-image2 during design iteration to generate reference mockups or art direction options.
- Do not make GPT-image2 or image generation a runtime dependency.
- The final app UI must be deterministic React + CSS.

State handling:

```text
empty
  show song metadata form and concise example

queued/running
  show stage progress and partial evidence if available

completed
  show evidence, analysis, reports, and prompt cards

failed
  show actionable error and preserve input for retry
```

## Observability

Every job should emit structured logs with:

```text
job_id
stage
source_platform when applicable
llm_provider
llm_model
latency_ms when applicable
evidence_count when applicable
error_message when applicable
```

Required events:

```text
analysis_job.created
search_adapter.started
search_adapter.completed
search_adapter.failed
evidence.normalized
llm.request.started
llm.request.completed
llm.request.failed
report.rendered
analysis_job.completed
analysis_job.failed
```

LLM call logs must persist request hashes and status, but should not persist unnecessary raw prompt payloads by default. This reduces log bloat and avoids accidental sensitive-data retention.

## Guardrails

Input guardrails:

- Validate and trim all fields.
- Require `song_name`.
- Cap input lengths.
- Return clear validation errors.

Search guardrails:

- Per-adapter timeout.
- Per-adapter failure isolation.
- Source attribution required.
- Confidence scoring required.

LLM guardrails:

- Check Ollama availability at startup or first use.
- Fail gracefully when Ollama is unavailable.
- Retry malformed structured JSON once with a repair prompt.
- Fall back to a failed job with a clear reason if repair fails.
- Keep mock provider available for tests.

Report guardrails:

- Do not present inferred details as verified facts.
- Always include limitations when evidence is weak.
- Always mark audio analysis as skipped when no audio was provided.

## Testing Strategy

Backend tests:

```text
input validation
evidence normalization
mock provider analysis flow
report renderer
Ollama unavailable graceful failure
LLM malformed JSON retry/failure behavior
```

Frontend tests:

```text
form validation
job polling states
failed job rendering
completed report rendering
prompt card copy behavior
```

Integration tests:

```text
create job -> mock analysis -> persisted report
create job -> source adapter failure -> completed low-confidence report
create job -> Ollama unavailable -> failed job with actionable reason
```

Manual smoke test with Ollama:

```text
1. Start Ollama locally.
2. Use llama3:latest as the configured model.
3. Submit a known song.
4. Confirm job completes, logs stage transitions, and report includes skipped audio_analysis.
```

## Implementation Plan Boundary

This design is ready for a task plan. Recommended first implementation milestones:

```text
1. Project scaffold and configuration
2. PostgreSQL schema and persistence layer
3. Backend job pipeline with mock provider
4. Ollama provider and LLM logging
5. Report renderer and prompt generator
6. React hybrid UI
7. End-to-end smoke tests and docs
```

Subagent-driven development should only start after the implementation plan is written and approved. Each independent task should get a fresh implementer subagent, followed by spec compliance review and code quality review.
