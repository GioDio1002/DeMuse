# DeMuse Backend

FastAPI service for DeMuse song analysis and AI music prompt generation.

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m pytest
```

The backend targets PostgreSQL. Copy `.env.example` to `.env` at the repository root for local configuration.
