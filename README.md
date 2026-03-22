# Apex Capital Month-End Close Platform

Autonomous month-end close orchestration platform for eight portfolio companies, built with a FastAPI backend and a React TypeScript frontend.

## What is included

- 10-agent orchestration flow covering validation, variance review, accruals, intercompany eliminations, consolidation, and reporting
- FastAPI API with Swagger docs at `http://localhost:8000/docs`
- Socket.IO live activity feed at `/socket.io`
- SQLAlchemy data model with generated assignment data ingestion
- React dashboard with portfolio view, company drill-down, reports, exports, and settings
- HTML stakeholder email preview and PDF financial package export
- Docker Compose setup for Postgres, Redis, backend, Celery worker, and frontend

## Tech stack

- Backend: Python, FastAPI, SQLAlchemy, APScheduler, Celery, Redis
- Frontend: React, TypeScript, Vite, Tailwind CSS, TanStack Query, Recharts
- Infrastructure: Docker, Docker Compose, PostgreSQL

## Local setup

1. Copy `.env.example` to `.env`.
2. Backend local run:
   - `cd backend`
   - `python3 -m venv .venv && source .venv/bin/activate`
   - `pip install -r requirements.txt`
   - `uvicorn app.main:socket_app --reload`
3. Frontend local run:
   - `cd frontend`
   - `npm install`
   - `npm run dev`
4. Open:
   - Frontend: `http://localhost:5173`
   - API docs: `http://localhost:8000/docs`
   - Email preview: `http://localhost:8000/api/reports/email-preview`

## Docker setup

1. Copy `.env.example` to `.env`.
2. Run `docker compose up --build`.
3. Open `http://localhost:5173`.

## Key endpoints

- `GET /api/overview`
- `GET /api/companies`
- `GET /api/companies/{slug}`
- `GET /api/activities`
- `GET /api/reports`
- `GET /api/reports/email-preview`
- `GET /api/settings`
- `GET /api/exports/variances.csv`
- `GET /api/exports/financial-package.pdf`
- `POST /api/admin/run-close`
- `Socket.IO /socket.io`

## Docs

- [Architecture](./docs/architecture.md)
- [Workflow](./docs/workflows.md)
- [Written Summary](./docs/summary.md)

## Notes

- The backend defaults to SQLite for simple local startup, while Docker Compose uses PostgreSQL.
- Celery wiring is included; set `ENABLE_CELERY=true` to route scheduled work through Redis-backed tasks.
- Agno agent definitions are wired in `backend/app/agents.py`. If `ANTHROPIC_API_KEY` is not set, the app falls back to deterministic local commentary so the project still runs locally.
- Email content is rendered through Jinja2 templates in `backend/app/templates`.
- Backend tests: `cd backend && .venv/bin/pytest -q`
