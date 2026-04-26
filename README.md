# DeMuse

DeMuse is a greenfield SaaS MVP for song analysis and AI music prompt generation.

## Stack

- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, PostgreSQL
- Frontend: Vite, React, TypeScript, Vitest
- LLM: Ollama by default, with later mock/provider abstractions

## Local Setup

Start PostgreSQL:

```bash
docker compose up -d postgres
```

Configure environment:

```bash
cp .env.example .env
```

Run backend checks:

```bash
cd backend
python -m pytest
```

Run frontend checks:

```bash
cd frontend
npm install
npm test -- --passWithNoTests
```

## Developer Commands

```bash
cd frontend && npm run dev
cd frontend && npm run build
cd backend && python -m pytest
```
