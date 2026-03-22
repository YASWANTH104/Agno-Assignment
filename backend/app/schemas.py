from datetime import datetime

from pydantic import BaseModel


class SummaryCard(BaseModel):
    label: str
    value: float
    formatted: str
    change_pct: float | None = None


class OverviewResponse(BaseModel):
    period: str
    total_revenue: float
    total_ebitda: float
    total_cash: float
    close_completion: float
    open_issues: int
    critical_issues: int
    active_agents: list[str]
    summary_cards: list[SummaryCard]


class CompanyListItem(BaseModel):
    slug: str
    name: str
    industry: str
    annual_revenue: float
    employees: int
    period: str
    revenue: float
    ebitda: float
    cash: float
    close_completion: float
    open_issues: int
    health: str


class VarianceItem(BaseModel):
    metric: str
    actual: float
    budget: float
    prior: float
    variance_pct: float
    priority: str
    commentary: str


class IssueItem(BaseModel):
    id: int
    agent_name: str
    severity: str
    category: str
    title: str
    detail: str
    amount: float
    status: str
    created_at: datetime


class ActivityItem(BaseModel):
    id: int
    company: str | None = None
    agent_name: str
    level: str
    message: str
    detail: dict
    created_at: datetime


class CompanyDetailResponse(BaseModel):
    slug: str
    name: str
    industry: str
    annual_revenue: float
    employees: int
    cfo_email: str
    snapshots: list[dict]
    variances: list[VarianceItem]
    issues: list[IssueItem]


class SettingsResponse(BaseModel):
    variance_threshold_pct: float
    variance_threshold_amount: float
    daily_summary_hour_utc: int
    orchestration_interval_seconds: int
    notifications_enabled: bool


class ReportResponse(BaseModel):
    id: int
    report_type: str
    title: str
    content: str
    metadata_json: dict
    created_at: datetime

