# Architecture

```mermaid
flowchart LR
    Scheduler[APScheduler / Celery Beat] --> Orchestrator[Orchestrator Agent]
    Orchestrator --> TB[Trial Balance Validator]
    Orchestrator --> Variance[Variance Analysis]
    Orchestrator --> Cash[Cash Flow Reconciliation]
    TB --> Accrual[Accrual Verification]
    Variance --> RevRec[Revenue Recognition]
    Cash --> Expense[Expense Categorization]
    Accrual --> Interco[Intercompany Elimination]
    RevRec --> Interco
    Expense --> Interco
    Interco --> Consolidation[Consolidation Agent]
    Consolidation --> Reporting[Reporting & Communication Agent]
    Reporting --> UI[React Command Center]
    Reporting --> Email[Jinja2 Email Templates]
    UI --> WS[Socket.IO Feed]
    WS --> Backend[FastAPI]
    Backend --> DB[(PostgreSQL / SQLite fallback)]
    Backend --> Redis[(Redis)]
```

## Components

- `frontend/`: React + TypeScript + Tailwind command center.
- `backend/app/main.py`: FastAPI app, API routes, export endpoints, Socket.IO ASGI app, startup scheduler.
- `backend/app/orchestration.py`: 10-agent workflow simulation with portfolio-wide coordination.
- `backend/app/data_pipeline.py`: generator-backed dataset creation and CSV ingestion into database metrics, variances, and issues.
- `backend/app/seed.py`: database bootstrap that loads the generated assignment dataset.
- `backend/app/models.py`: SQLAlchemy schema for companies, metrics, issues, activities, reports, workflow runs, and settings.
- `backend/app/reporting.py`: HTML email rendering and PDF financial package generation.
