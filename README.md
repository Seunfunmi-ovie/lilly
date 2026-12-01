# Lilly Pet Tracker — Backend (FastAPI + SQLAlchemy + Alembic)

Species-aware pet care API for dog and cat owners.

## Run locally
```bash
uv sync
uv run alembic upgrade head
uv run uvicorn main.lilly:ap[reminder_controller.py](app/controllers/reminder_controller.py)p --reload --port 8000
```

## Run tests
```bash
uv run pytest -v
```

## Run with PostgreSQL (Docker Compose)
```bash
cp .env.example .env
docker compose up --build
```
