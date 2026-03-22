from __future__ import annotations

import asyncio
import random
from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents import generate_reasoning
from app.models import ActivityLog, Company, Issue, MetricSnapshot, ReportArtifact, WorkflowRun
from app.realtime import broadcast
from app.reporting import refresh_reporting_artifacts


AGENT_SEQUENCE = [
    "Orchestrator Agent",
    "Trial Balance Validator Agent",
    "Variance Analysis Agent",
    "Cash Flow Reconciliation Agent",
    "Accrual Verification Agent",
    "Revenue Recognition Agent",
    "Expense Categorization Agent",
    "Intercompany Elimination Agent",
    "Consolidation Agent",
    "Reporting & Communication Agent",
]


def _log(
    db: Session,
    agent_name: str,
    message: str,
    company_id: int | None = None,
    level: str = "info",
    detail: dict | None = None,
) -> ActivityLog:
    entry = ActivityLog(
        company_id=company_id,
        agent_name=agent_name,
        level=level,
        message=message,
        detail=detail or {},
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


async def _broadcast_activity(entry: ActivityLog, company_name: str | None = None) -> None:
    await broadcast(
        {
            "type": "activity",
            "payload": {
                "id": entry.id,
                "company": company_name,
                "agent_name": entry.agent_name,
                "level": entry.level,
                "message": entry.message,
                "detail": entry.detail,
                "created_at": entry.created_at.isoformat(),
            },
        }
    )


def latest_snapshot(db: Session, company_id: int) -> MetricSnapshot:
    return db.scalars(
        select(MetricSnapshot)
        .where(MetricSnapshot.company_id == company_id)
        .order_by(desc(MetricSnapshot.period_label))
        .limit(1)
    ).one()


async def run_close_cycle(db: Session) -> None:
    rng = random.Random()
    workflow = WorkflowRun(status="running", progress=0.0, summary="Month-end close orchestration started.")
    db.add(workflow)
    db.commit()
    db.refresh(workflow)

    kickoff = _log(db, "Orchestrator Agent", "Month-end close cycle started for all portfolio companies.")
    await _broadcast_activity(kickoff)

    companies = list(db.scalars(select(Company).order_by(Company.name)).all())
    total_steps = (len(companies) * 6) + 4
    completed_steps = 0

    for company in companies:
        snapshot = latest_snapshot(db, company.id)
        for agent_name, message in [
            ("Trial Balance Validator Agent", "Validated trial balance integrity and account balancing."),
            ("Variance Analysis Agent", "Generated material variance commentary against budget and prior month."),
            ("Cash Flow Reconciliation Agent", "Reconciled bank movements and indirect cash flow drivers."),
            ("Accrual Verification Agent", "Reviewed recurring accrual schedule and late close adjustments."),
            ("Revenue Recognition Agent", "Checked ASC 606 timing and deferred revenue consistency."),
            ("Expense Categorization Agent", "Flagged misclassifications and proposed reclass entries."),
        ]:
            entry = _log(
                db,
                agent_name,
                generate_reasoning(agent_name, company.name, message),
                company_id=company.id,
                detail={"company_slug": company.slug, "period": snapshot.period_label},
            )
            snapshot.close_completion = min(99.0, snapshot.close_completion + rng.uniform(1.5, 4.0))
            snapshot.health = "green" if snapshot.close_completion >= 85 else "yellow"
            if rng.random() < 0.18:
                db.add(
                    Issue(
                        company_id=company.id,
                        agent_name=agent_name,
                        severity="medium",
                        category="workflow",
                        title=f"{agent_name} follow-up required",
                        detail=f"{company.name} needs a finance reviewer for an exception identified during autonomous close.",
                        amount=rng.uniform(10000, 90000),
                    )
                )
                snapshot.open_issues += 1
            db.commit()
            await _broadcast_activity(entry, company.name)
            completed_steps += 1
            workflow.progress = round((completed_steps / total_steps) * 100, 1)
            db.commit()

    for agent_name, message in [
        ("Intercompany Elimination Agent", "Matched and proposed elimination entries across all entities."),
        ("Consolidation Agent", "Published consolidated P&L, balance sheet, and cash flow package."),
        ("Reporting & Communication Agent", "Generated executive summary email and board reporting artifacts."),
        ("Orchestrator Agent", "Month-end close cycle completed successfully."),
    ]:
        entry = _log(db, agent_name, generate_reasoning(agent_name, None, message))
        await _broadcast_activity(entry)
        completed_steps += 1
        workflow.progress = round((completed_steps / total_steps) * 100, 1)
        db.commit()

    db.add(
        ReportArtifact(
            report_type="close-status",
            title=f"Close Completion Update {datetime.utcnow():%Y-%m-%d %H:%M}",
            content="Autonomous close cycle completed. Consolidation package refreshed and stakeholder notifications queued.",
            metadata_json={"workflow_id": workflow.id, "company_count": len(companies)},
        )
    )
    workflow.status = "completed"
    workflow.progress = 100.0
    workflow.completed_at = datetime.utcnow()
    workflow.summary = "Autonomous workflow finished with updated consolidations and stakeholder reporting."
    db.commit()
    refresh_reporting_artifacts(db, reason="close-cycle")
    await broadcast({"type": "workflow", "payload": {"status": "completed", "workflow_id": workflow.id}})


def run_close_cycle_sync(db: Session) -> None:
    asyncio.run(run_close_cycle(db))
