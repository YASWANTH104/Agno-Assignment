from __future__ import annotations

import asyncio
import csv
import os
from contextlib import asynccontextmanager
from io import StringIO

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from socketio import ASGIApp
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.db import Base, SessionLocal, engine, get_db
from app.models import ActivityLog, Company, Issue, MetricSnapshot, ReportArtifact, SystemSetting, Variance
from app.orchestration import AGENT_SEQUENCE, run_close_cycle
from app.realtime import sio
from app.reporting import build_financial_package_pdf, render_email_preview
from app.schemas import (
    ActivityItem,
    CompanyDetailResponse,
    CompanyListItem,
    IssueItem,
    OverviewResponse,
    ReportResponse,
    SettingsResponse,
    SummaryCard,
    VarianceItem,
)
from app.seed import seed_database
from app.tasks import run_close_cycle_task


settings = get_settings()
scheduler = AsyncIOScheduler()


def currency(value: float) -> str:
    return f"${value:,.0f}"


async def scheduled_cycle() -> None:
    if settings.enable_celery:
        run_close_cycle_task.delay()
        return
    await run_close_cycle_in_new_session()


async def run_close_cycle_in_new_session() -> None:
    db = SessionLocal()
    try:
        await run_close_cycle(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    scheduler_enabled = "PYTEST_CURRENT_TEST" not in os.environ
    if scheduler_enabled:
        if not scheduler.running:
            scheduler.add_job(scheduled_cycle, "interval", seconds=settings.schedule_interval_seconds, id="close-cycle", replace_existing=True)
            scheduler.start()
        asyncio.create_task(scheduled_cycle())
    yield
    if scheduler_enabled and scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get(f"{settings.api_prefix}/overview", response_model=OverviewResponse)
def get_overview(db: Session = Depends(get_db)) -> OverviewResponse:
    latest_period = db.scalar(select(func.max(MetricSnapshot.period_label)))
    snapshots = list(db.scalars(select(MetricSnapshot).where(MetricSnapshot.period_label == latest_period)).all())
    issues = list(db.scalars(select(Issue)).all())

    total_revenue = sum(item.revenue for item in snapshots)
    total_ebitda = sum(item.ebitda for item in snapshots)
    total_cash = sum(item.cash for item in snapshots)
    completion = sum(item.close_completion for item in snapshots) / len(snapshots)
    open_issues = sum(item.open_issues for item in snapshots)
    critical_issues = len([issue for issue in issues if issue.severity == "high" and issue.status == "open"])

    return OverviewResponse(
        period=latest_period,
        total_revenue=total_revenue,
        total_ebitda=total_ebitda,
        total_cash=total_cash,
        close_completion=completion,
        open_issues=open_issues,
        critical_issues=critical_issues,
        active_agents=AGENT_SEQUENCE[:5],
        summary_cards=[
            SummaryCard(label="Revenue", value=total_revenue, formatted=currency(total_revenue)),
            SummaryCard(label="EBITDA", value=total_ebitda, formatted=currency(total_ebitda)),
            SummaryCard(label="Cash", value=total_cash, formatted=currency(total_cash)),
            SummaryCard(label="Close %", value=completion, formatted=f"{completion:.1f}%"),
        ],
    )


@app.get(f"{settings.api_prefix}/companies", response_model=list[CompanyListItem])
def get_companies(db: Session = Depends(get_db)) -> list[CompanyListItem]:
    latest_period = db.scalar(select(func.max(MetricSnapshot.period_label)))
    companies = list(db.scalars(select(Company).options(joinedload(Company.snapshots)).order_by(Company.name)).unique().all())
    items: list[CompanyListItem] = []
    for company in companies:
        snapshot = next(item for item in company.snapshots if item.period_label == latest_period)
        items.append(
            CompanyListItem(
                slug=company.slug,
                name=company.name,
                industry=company.industry,
                annual_revenue=company.annual_revenue,
                employees=company.employees,
                period=snapshot.period_label,
                revenue=snapshot.revenue,
                ebitda=snapshot.ebitda,
                cash=snapshot.cash,
                close_completion=snapshot.close_completion,
                open_issues=snapshot.open_issues,
                health=snapshot.health,
            )
        )
    return items


@app.get(f"{settings.api_prefix}/companies/{{slug}}", response_model=CompanyDetailResponse)
def get_company_detail(slug: str, db: Session = Depends(get_db)) -> CompanyDetailResponse:
    company = db.scalar(select(Company).where(Company.slug == slug))
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    snapshots = list(db.scalars(select(MetricSnapshot).where(MetricSnapshot.company_id == company.id).order_by(MetricSnapshot.period_label)).all())
    variances = list(db.scalars(select(Variance).where(Variance.company_id == company.id).order_by(desc(func.abs(Variance.variance_pct)))).all())
    issues = list(db.scalars(select(Issue).where(Issue.company_id == company.id).order_by(desc(Issue.created_at))).all())

    return CompanyDetailResponse(
        slug=company.slug,
        name=company.name,
        industry=company.industry,
        annual_revenue=company.annual_revenue,
        employees=company.employees,
        cfo_email=company.cfo_email,
        snapshots=[
            {
                "period": snapshot.period_label,
                "revenue": snapshot.revenue,
                "budgetRevenue": snapshot.budget_revenue,
                "priorRevenue": snapshot.prior_revenue,
                "ebitda": snapshot.ebitda,
                "budgetEbitda": snapshot.budget_ebitda,
                "cash": snapshot.cash,
                "closeCompletion": snapshot.close_completion,
                "openIssues": snapshot.open_issues,
                "health": snapshot.health,
            }
            for snapshot in snapshots
        ],
        variances=[VarianceItem.model_validate(variance, from_attributes=True) for variance in variances],
        issues=[IssueItem.model_validate(issue, from_attributes=True) for issue in issues],
    )


@app.get(f"{settings.api_prefix}/activities", response_model=list[ActivityItem])
def get_activities(limit: int = 40, db: Session = Depends(get_db)) -> list[ActivityItem]:
    activities = list(
        db.scalars(select(ActivityLog).options(joinedload(ActivityLog.company)).order_by(desc(ActivityLog.created_at)).limit(limit)).unique().all()
    )
    return [
        ActivityItem(
            id=item.id,
            company=item.company.name if item.company else None,
            agent_name=item.agent_name,
            level=item.level,
            message=item.message,
            detail=item.detail,
            created_at=item.created_at,
        )
        for item in activities
    ]


@app.get(f"{settings.api_prefix}/reports", response_model=list[ReportResponse])
def get_reports(db: Session = Depends(get_db)) -> list[ReportResponse]:
    artifacts = list(db.scalars(select(ReportArtifact).order_by(desc(ReportArtifact.created_at)).limit(12)).all())
    return [ReportResponse.model_validate(item, from_attributes=True) for item in artifacts]


@app.get(f"{settings.api_prefix}/reports/email-preview", response_class=HTMLResponse)
def get_email_preview(db: Session = Depends(get_db)) -> str:
    return render_email_preview(db)


@app.get(f"{settings.api_prefix}/settings", response_model=SettingsResponse)
def get_platform_settings(db: Session = Depends(get_db)) -> SettingsResponse:
    platform = db.get(SystemSetting, "platform")
    value = platform.value if platform else {}
    return SettingsResponse(**value)


@app.post(f"{settings.api_prefix}/admin/run-close")
async def trigger_close(background_tasks: BackgroundTasks) -> dict:
    background_tasks.add_task(run_close_cycle_in_new_session)
    return {"status": "queued"}


@app.get(f"{settings.api_prefix}/exports/variances.csv")
def export_variances(db: Session = Depends(get_db)) -> Response:
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["company", "period", "metric", "actual", "budget", "prior", "variance_pct", "priority", "commentary"])
    rows = db.execute(select(Variance, Company.name).join(Company, Company.id == Variance.company_id)).all()
    for variance, company_name in rows:
        writer.writerow(
            [
                company_name,
                variance.period_label,
                variance.metric,
                round(variance.actual, 2),
                round(variance.budget, 2),
                round(variance.prior, 2),
                round(variance.variance_pct, 2),
                variance.priority,
                variance.commentary,
            ]
        )
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=variance-report.csv"},
    )


@app.get(f"{settings.api_prefix}/exports/financial-package.pdf")
def export_financial_package_pdf(db: Session = Depends(get_db)) -> Response:
    pdf_bytes = build_financial_package_pdf(db)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=financial-package.pdf"},
    )


@sio.event
async def connect(sid: str, environ: dict, auth: dict | None) -> None:
    return None


@sio.event
async def disconnect(sid: str) -> None:
    return None


socket_app = ASGIApp(sio, other_asgi_app=app)
