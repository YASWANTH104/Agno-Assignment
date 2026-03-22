export type Overview = {
  period: string;
  total_revenue: number;
  total_ebitda: number;
  total_cash: number;
  close_completion: number;
  open_issues: number;
  critical_issues: number;
  active_agents: string[];
  summary_cards: { label: string; value: number; formatted: string }[];
};

export type Company = {
  slug: string;
  name: string;
  industry: string;
  annual_revenue: number;
  employees: number;
  period: string;
  revenue: number;
  ebitda: number;
  cash: number;
  close_completion: number;
  open_issues: number;
  health: "green" | "yellow" | "red";
};

export type CompanyDetail = {
  slug: string;
  name: string;
  industry: string;
  annual_revenue: number;
  employees: number;
  cfo_email: string;
  snapshots: Array<{
    period: string;
    revenue: number;
    budgetRevenue: number;
    priorRevenue: number;
    ebitda: number;
    budgetEbitda: number;
    cash: number;
    closeCompletion: number;
    openIssues: number;
    health: "green" | "yellow" | "red";
  }>;
  variances: Array<{
    metric: string;
    actual: number;
    budget: number;
    prior: number;
    variance_pct: number;
    priority: string;
    commentary: string;
  }>;
  issues: Array<{
    id: number;
    agent_name: string;
    severity: string;
    category: string;
    title: string;
    detail: string;
    amount: number;
    status: string;
    created_at: string;
  }>;
};

export type Activity = {
  id: number;
  company: string | null;
  agent_name: string;
  level: string;
  message: string;
  detail: Record<string, unknown>;
  created_at: string;
};

export type Report = {
  id: number;
  report_type: string;
  title: string;
  content: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
};

export type Settings = {
  variance_threshold_pct: number;
  variance_threshold_amount: number;
  daily_summary_hour_utc: number;
  orchestration_interval_seconds: number;
  notifications_enabled: boolean;
};

