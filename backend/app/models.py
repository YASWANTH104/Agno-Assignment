from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    industry: Mapped[str] = mapped_column(String(120))
    annual_revenue: Mapped[float] = mapped_column(Float)
    employees: Mapped[int] = mapped_column(Integer)
    cfo_email: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32), default="active")

    snapshots: Mapped[list["MetricSnapshot"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    variances: Mapped[list["Variance"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    issues: Mapped[list["Issue"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    activities: Mapped[list["ActivityLog"]] = relationship(back_populates="company")


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    period_label: Mapped[str] = mapped_column(String(7), index=True)
    revenue: Mapped[float] = mapped_column(Float)
    budget_revenue: Mapped[float] = mapped_column(Float)
    prior_revenue: Mapped[float] = mapped_column(Float)
    ebitda: Mapped[float] = mapped_column(Float)
    budget_ebitda: Mapped[float] = mapped_column(Float)
    cash: Mapped[float] = mapped_column(Float)
    close_completion: Mapped[float] = mapped_column(Float, default=0.0)
    open_issues: Mapped[int] = mapped_column(Integer, default=0)
    health: Mapped[str] = mapped_column(String(16), default="green")

    company: Mapped[Company] = relationship(back_populates="snapshots")


class Variance(Base):
    __tablename__ = "variances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    period_label: Mapped[str] = mapped_column(String(7), index=True)
    metric: Mapped[str] = mapped_column(String(64))
    actual: Mapped[float] = mapped_column(Float)
    budget: Mapped[float] = mapped_column(Float)
    prior: Mapped[float] = mapped_column(Float)
    variance_pct: Mapped[float] = mapped_column(Float)
    priority: Mapped[str] = mapped_column(String(16), default="medium")
    commentary: Mapped[str] = mapped_column(Text)

    company: Mapped[Company] = relationship(back_populates="variances")


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    agent_name: Mapped[str] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(16))
    category: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text)
    amount: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    company: Mapped[Company] = relationship(back_populates="issues")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id"), nullable=True, index=True)
    agent_name: Mapped[str] = mapped_column(String(120))
    level: Mapped[str] = mapped_column(String(16), default="info")
    message: Mapped[str] = mapped_column(String(240))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    company: Mapped[Company | None] = relationship(back_populates="activities")


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(32), default="running")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    summary: Mapped[str] = mapped_column(Text, default="")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict)


class ReportArtifact(Base):
    __tablename__ = "report_artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_type: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

