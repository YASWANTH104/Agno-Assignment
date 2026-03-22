from __future__ import annotations

from io import BytesIO
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models import Company, Issue, MetricSnapshot, ReportArtifact


template_env = Environment(
    loader=FileSystemLoader(str(Path(__file__).parent / "templates")),
    autoescape=select_autoescape(["html", "xml"]),
)


def portfolio_summary(db: Session) -> dict[str, float | str]:
    latest_period = db.scalar(select(func.max(MetricSnapshot.period_label)))
    snapshots = list(db.scalars(select(MetricSnapshot).where(MetricSnapshot.period_label == latest_period)).all())
    critical_issues = db.query(Issue).filter(Issue.severity == "high", Issue.status == "open").count()
    completion = round(sum(item.close_completion for item in snapshots) / max(len(snapshots), 1), 1)
    return {
        "period": latest_period,
        "completion": completion,
        "critical_issues": critical_issues,
        "revenue": float(sum(item.revenue for item in snapshots)),
        "ebitda": float(sum(item.ebitda for item in snapshots)),
        "cash": float(sum(item.cash for item in snapshots)),
    }


def render_email_preview(db: Session) -> str:
    summary = portfolio_summary(db)
    top_issues = list(db.scalars(select(Issue).order_by(desc(Issue.created_at)).limit(5)).all())
    template = template_env.get_template("daily_summary.html")
    return template.render(
        summary=f"Portfolio close for {summary['period']} is {summary['completion']}% complete.",
        period=summary["period"],
        completion=summary["completion"],
        critical_issues=summary["critical_issues"],
        top_issues=top_issues,
    )


def refresh_reporting_artifacts(db: Session, reason: str) -> None:
    summary = portfolio_summary(db)
    email_html = render_email_preview(db)
    top_company = db.scalar(select(Company).order_by(desc(Company.annual_revenue)).limit(1))
    artifacts = [
        ReportArtifact(
            report_type="executive-summary",
            title=f"Executive Summary {summary['period']}",
            content=(
                f"Close completion is {summary['completion']}% for {summary['period']}. "
                f"Consolidated revenue is ${summary['revenue']:,.0f}, EBITDA is ${summary['ebitda']:,.0f}, and cash is ${summary['cash']:,.0f}."
            ),
            metadata_json={"reason": reason, "period": summary["period"]},
        ),
        ReportArtifact(
            report_type="email-preview",
            title=f"Stakeholder Email Preview {summary['period']}",
            content=email_html,
            metadata_json={"reason": reason, "format": "html"},
        ),
        ReportArtifact(
            report_type="board-note",
            title=f"Board Note {summary['period']}",
            content=(
                f"Primary focus remains on eliminating critical close items and confirming intercompany balances. "
                f"Largest portfolio company by annual revenue is {top_company.name if top_company else 'N/A'}."
            ),
            metadata_json={"reason": reason},
        ),
    ]
    for artifact in artifacts:
        db.add(artifact)
    db.commit()


def build_financial_package_pdf(db: Session) -> bytes:
    summary = portfolio_summary(db)
    snapshots = list(
        db.execute(
            select(Company.name, MetricSnapshot.revenue, MetricSnapshot.ebitda, MetricSnapshot.cash, MetricSnapshot.open_issues)
            .join(MetricSnapshot, MetricSnapshot.company_id == Company.id)
            .where(MetricSnapshot.period_label == summary["period"])
            .order_by(Company.name)
        ).all()
    )

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50
    pdf.setTitle("Apex Financial Package")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(40, y, f"Apex Capital Financial Package - {summary['period']}")
    y -= 30
    pdf.setFont("Helvetica", 11)
    pdf.drawString(40, y, f"Completion: {summary['completion']}%")
    y -= 16
    pdf.drawString(40, y, f"Revenue: ${summary['revenue']:,.0f}   EBITDA: ${summary['ebitda']:,.0f}   Cash: ${summary['cash']:,.0f}")
    y -= 28
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(40, y, "Company Summary")
    y -= 20
    pdf.setFont("Helvetica", 10)
    for company_name, revenue, ebitda, cash, open_issues in snapshots:
        if y < 70:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 10)
        pdf.drawString(40, y, f"{company_name}")
        pdf.drawRightString(width - 40, y, f"Revenue ${revenue:,.0f} | EBITDA ${ebitda:,.0f} | Cash ${cash:,.0f} | Issues {open_issues}")
        y -= 16
    pdf.save()
    return buffer.getvalue()
