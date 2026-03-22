import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ActivitySquare, AlertTriangle, ArrowDownToLine, Building2, CircleDollarSign, FileText, LoaderCircle, Mail, Play, TimerReset } from "lucide-react";
import { io } from "socket.io-client";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  BarChart,
  Bar,
} from "recharts";
import { api } from "./api/client";
import { Badge } from "./components/ui/badge";
import { Card } from "./components/ui/card";
import type { Activity, Company } from "./types";

function money(value: number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value);
}

function compactMoney(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value);
}

function tooltipMoney(value: string | number | undefined): string {
  return money(typeof value === "number" ? value : Number(value ?? 0));
}

function stripHtml(html: string): string {
  return html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
}

function reportPreview(reportType: string, content: string): string {
  const normalized = reportType === "email-preview" ? stripHtml(content) : content;
  return normalized.length > 240 ? `${normalized.slice(0, 240)}...` : normalized;
}

function healthTone(health: Company["health"]): string {
  if (health === "green") return "bg-emerald-100 text-emerald-700";
  if (health === "yellow") return "bg-amber-100 text-amber-700";
  return "bg-rose-100 text-rose-700";
}

export default function App() {
  const queryClient = useQueryClient();
  const [selectedCompany, setSelectedCompany] = useState<string | null>(null);
  const [liveActivities, setLiveActivities] = useState<Activity[]>([]);
  const [workflowStatus, setWorkflowStatus] = useState<string>("Idle");
  const [socketState, setSocketState] = useState<"connecting" | "connected" | "disconnected">("connecting");

  const overview = useQuery({ queryKey: ["overview"], queryFn: api.overview, refetchInterval: 30000 });
  const companies = useQuery({ queryKey: ["companies"], queryFn: api.companies, refetchInterval: 30000 });
  const activities = useQuery({ queryKey: ["activities"], queryFn: api.activities, refetchInterval: 15000 });
  const reports = useQuery({ queryKey: ["reports"], queryFn: api.reports, refetchInterval: 30000 });
  const settings = useQuery({ queryKey: ["settings"], queryFn: api.settings, refetchInterval: 60000 });
  const companyDetail = useQuery({
    queryKey: ["company", selectedCompany],
    queryFn: () => api.company(selectedCompany!),
    enabled: Boolean(selectedCompany),
  });
  const runClose = useMutation({
    mutationFn: api.runClose,
    onMutate: () => setWorkflowStatus("Queueing close cycle..."),
    onSuccess: () => {
      setWorkflowStatus("Close cycle queued");
      void queryClient.invalidateQueries({ queryKey: ["activities"] });
    },
    onError: () => setWorkflowStatus("Failed to queue close cycle"),
  });

  useEffect(() => {
    if (!selectedCompany && companies.data?.[0]) {
      setSelectedCompany(companies.data[0].slug);
    }
    if (selectedCompany && companies.data && !companies.data.some((company) => company.slug === selectedCompany)) {
      setSelectedCompany(companies.data[0]?.slug ?? null);
    }
  }, [companies.data, selectedCompany]);

  useEffect(() => {
    const base = import.meta.env.VITE_SOCKET_URL ?? "http://localhost:8000";
    const socket = io(base, { path: "/socket.io", transports: ["websocket"] });
    socket.on("connect", () => setSocketState("connected"));
    socket.on("disconnect", () => setSocketState("disconnected"));
    socket.on("connect_error", () => setSocketState("disconnected"));
    socket.on("agent_update", (data: { type: string; payload: Activity | { status?: string } }) => {
      if (data.type === "activity") {
        setLiveActivities((current) => [data.payload as Activity, ...current].slice(0, 12));
        setWorkflowStatus("Workflow running");
        void queryClient.invalidateQueries({ queryKey: ["activities"] });
        void queryClient.invalidateQueries({ queryKey: ["companies"] });
        void queryClient.invalidateQueries({ queryKey: ["overview"] });
        void queryClient.invalidateQueries({ queryKey: ["reports"] });
        if (selectedCompany) {
          void queryClient.invalidateQueries({ queryKey: ["company", selectedCompany] });
        }
      }
      if (data.type === "workflow") {
        const payload = data.payload as { status?: string };
        setWorkflowStatus(payload.status === "completed" ? "Close cycle completed" : "Workflow updated");
        void queryClient.invalidateQueries({ queryKey: ["activities"] });
        void queryClient.invalidateQueries({ queryKey: ["companies"] });
        void queryClient.invalidateQueries({ queryKey: ["overview"] });
        void queryClient.invalidateQueries({ queryKey: ["reports"] });
        if (selectedCompany) {
          void queryClient.invalidateQueries({ queryKey: ["company", selectedCompany] });
        }
      }
    });
    return () => {
      socket.close();
    };
  }, [queryClient, selectedCompany]);

  const activityItems = useMemo(
    () => [...liveActivities, ...(activities.data ?? [])].filter((item, index, arr) => arr.findIndex((x) => x.id === item.id) === index).slice(0, 14),
    [activities.data, liveActivities],
  );

  if (overview.isLoading || companies.isLoading) {
    return <div className="flex min-h-screen items-center justify-center text-slate-600">Loading close command center...</div>;
  }

  if (overview.isError || companies.isError) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <Card className="max-w-lg p-6 text-center">
          <p className="text-lg font-semibold text-slate-900">Dashboard failed to load</p>
          <p className="mt-2 text-sm text-slate-600">Check that the FastAPI backend is running on `http://localhost:8000` and refresh the page.</p>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen px-4 py-6 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl flex-col gap-6">
        <Card className="overflow-hidden p-6">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-teal-700">Apex Capital Partners</p>
              <h1 className="mt-2 text-4xl font-semibold tracking-tight">Month-End Close Command Center</h1>
              <p className="mt-3 max-w-3xl text-sm text-slate-600">
                Autonomous 10-agent workflow covering trial balance validation, variance analysis, accruals, intercompany eliminations, consolidation, and stakeholder reporting.
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-2xl bg-slate-900 p-4 text-white">
                <p className="text-xs uppercase tracking-[0.18em] text-slate-300">Current Period</p>
                <p className="mt-2 text-2xl font-semibold">{overview.data?.period}</p>
              </div>
              <div className="rounded-2xl bg-teal-700 p-4 text-white">
                <p className="text-xs uppercase tracking-[0.18em] text-teal-100">Autonomous Cadence</p>
                <p className="mt-2 text-lg font-semibold">Every {settings.data?.orchestration_interval_seconds ?? 180}s</p>
                <p className="mt-1 text-xs text-teal-100">{workflowStatus}</p>
              </div>
            </div>
          </div>
        </Card>

        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {overview.data?.summary_cards.map((card) => (
            <Card key={card.label} className="p-5">
              <p className="text-sm font-medium text-slate-500">{card.label}</p>
              <p className="mt-2 text-3xl font-semibold">{card.formatted}</p>
            </Card>
          ))}
        </section>

        <section className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
          <Card className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-semibold">Portfolio Overview</h2>
                <p className="mt-1 text-sm text-slate-500">Consolidated revenue and EBITDA across all eight portfolio companies.</p>
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center gap-2 rounded-full bg-amber-50 px-4 py-2 text-sm font-semibold text-amber-700">
                  <AlertTriangle className="h-4 w-4" />
                  {overview.data?.critical_issues} critical issues
                </div>
                <button
                  type="button"
                  onClick={() => runClose.mutate()}
                  disabled={runClose.isPending}
                  className="inline-flex items-center gap-2 rounded-full bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {runClose.isPending ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                  Run close cycle
                </button>
              </div>
            </div>
            <div className="mt-6 grid gap-4 lg:grid-cols-2">
              <div className="h-72 rounded-3xl bg-slate-50 p-4">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={companies.data}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="name" hide />
                    <YAxis />
                    <Tooltip formatter={(value) => tooltipMoney(value as string | number | undefined)} />
                    <Bar dataKey="revenue" fill="#0f766e" radius={[10, 10, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-4 rounded-3xl bg-slate-50 p-5">
                <div className="flex items-center gap-3">
                  <TimerReset className="h-5 w-5 text-teal-700" />
                  <div>
                    <p className="text-sm text-slate-500">Close Completion</p>
                    <p className="text-2xl font-semibold">{overview.data?.close_completion.toFixed(1)}%</p>
                  </div>
                </div>
                <div className="h-3 overflow-hidden rounded-full bg-slate-200">
                  <div className="h-full rounded-full bg-teal-700" style={{ width: `${overview.data?.close_completion ?? 0}%` }} />
                </div>
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                  <div className="min-w-0 rounded-2xl bg-white p-4">
                    <p className="text-xs uppercase tracking-wide text-slate-400">Revenue</p>
                    <p className="mt-2 text-lg font-semibold leading-tight text-slate-900">{compactMoney(overview.data?.total_revenue ?? 0)}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">{money(overview.data?.total_revenue ?? 0)}</p>
                  </div>
                  <div className="min-w-0 rounded-2xl bg-white p-4">
                    <p className="text-xs uppercase tracking-wide text-slate-400">EBITDA</p>
                    <p className="mt-2 text-lg font-semibold leading-tight text-slate-900">{compactMoney(overview.data?.total_ebitda ?? 0)}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">{money(overview.data?.total_ebitda ?? 0)}</p>
                  </div>
                  <div className="min-w-0 rounded-2xl bg-white p-4">
                    <p className="text-xs uppercase tracking-wide text-slate-400">Cash</p>
                    <p className="mt-2 text-lg font-semibold leading-tight text-slate-900">{compactMoney(overview.data?.total_cash ?? 0)}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">{money(overview.data?.total_cash ?? 0)}</p>
                  </div>
                </div>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-semibold">Live Agent Activity</h2>
              <div className="flex items-center gap-2 text-sm font-semibold text-teal-700">
                <ActivitySquare className="h-4 w-4" />
                <span className={socketState === "connected" ? "text-emerald-700" : socketState === "connecting" ? "text-amber-700" : "text-rose-700"}>
                  Socket.IO {socketState}
                </span>
              </div>
            </div>
            <div className="mt-5 max-h-[34rem] space-y-3 overflow-auto pr-1">
              {activityItems.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-sm text-slate-500">
                  Waiting for agent activity. Start a close cycle to populate the live feed.
                </div>
              ) : activityItems.map((activity) => (
                <div key={activity.id} className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-semibold">{activity.agent_name}</p>
                    <span className="text-xs text-slate-500">{new Date(activity.created_at).toLocaleTimeString()}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{activity.message}</p>
                  <p className="mt-2 text-xs uppercase tracking-wide text-slate-400">{activity.company ?? "Portfolio-wide"}</p>
                </div>
              ))}
            </div>
          </Card>
        </section>

        <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
          <Card className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-semibold">Company Drill-Down</h2>
                <p className="mt-1 text-sm text-slate-500">Eight entities with current close health, issue counts, and financial trend drill-ins.</p>
              </div>
              <a href={api.varianceExportUrl} className="inline-flex items-center gap-2 rounded-full bg-slate-900 px-4 py-2 text-sm font-semibold text-white">
                <ArrowDownToLine className="h-4 w-4" />
                Export variances
              </a>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-2">
              {companies.data?.map((company) => (
                <button
                  key={company.slug}
                  type="button"
                  onClick={() => setSelectedCompany(company.slug)}
                  className={`rounded-3xl border p-5 text-left transition focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2 ${
                    selectedCompany === company.slug ? "border-teal-700 bg-teal-50" : "border-slate-200 bg-white hover:border-teal-300"
                  }`}
                  aria-pressed={selectedCompany === company.slug}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="text-lg font-semibold">{company.name}</p>
                      <p className="mt-1 text-sm text-slate-500">{company.industry}</p>
                    </div>
                    <Badge className={healthTone(company.health)}>{company.health}</Badge>
                  </div>
                  <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    <div>
                      <p className="text-xs uppercase tracking-wide text-slate-400">Revenue</p>
                      <p className="mt-1 font-semibold">{money(company.revenue)}</p>
                    </div>
                    <div>
                      <p className="text-xs uppercase tracking-wide text-slate-400">Close %</p>
                      <p className="mt-1 font-semibold">{company.close_completion.toFixed(1)}%</p>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center justify-between text-sm">
                    <span className="text-slate-500">{company.open_issues} open issues</span>
                    <span className="font-medium text-slate-700">{company.employees} employees</span>
                  </div>
                </button>
              ))}
            </div>
          </Card>

          <Card className="p-6">
            {companyDetail.data ? (
              <>
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-xl font-semibold">{companyDetail.data.name}</h2>
                    <p className="mt-1 text-sm text-slate-500">
                      {companyDetail.data.industry} · CFO {companyDetail.data.cfo_email}
                    </p>
                  </div>
                  <div className="rounded-full bg-slate-100 px-4 py-2 text-sm font-semibold text-slate-700">
                    {money(companyDetail.data.annual_revenue)} annual revenue
                  </div>
                </div>
                <div className="mt-5 h-64 rounded-3xl bg-slate-50 p-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={companyDetail.data.snapshots}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="period" />
                      <YAxis />
                      <Tooltip formatter={(value) => tooltipMoney(value as string | number | undefined)} />
                      <Line type="monotone" dataKey="revenue" stroke="#0f766e" strokeWidth={3} />
                      <Line type="monotone" dataKey="budgetRevenue" stroke="#334155" strokeWidth={2} strokeDasharray="6 4" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
                <div className="mt-5">
                  <h3 className="text-sm font-semibold uppercase tracking-[0.15em] text-slate-500">Top Variances</h3>
                  <div className="mt-3 space-y-3">
                    {companyDetail.data.variances.length === 0 ? (
                      <div className="rounded-2xl border border-dashed border-slate-300 p-4 text-sm text-slate-500">No material variances found.</div>
                    ) : companyDetail.data.variances.slice(0, 4).map((variance) => (
                      <div key={variance.metric} className="rounded-2xl border border-slate-200 p-4">
                        <div className="flex items-center justify-between gap-3">
                          <p className="font-semibold">{variance.metric}</p>
                          <Badge className={variance.priority === "high" ? "bg-rose-100 text-rose-700" : "bg-amber-100 text-amber-700"}>
                            {variance.variance_pct.toFixed(1)}%
                          </Badge>
                        </div>
                        <p className="mt-2 text-sm text-slate-600">{variance.commentary}</p>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="mt-5">
                  <h3 className="text-sm font-semibold uppercase tracking-[0.15em] text-slate-500">Issue Tracker</h3>
                  <div className="mt-3 space-y-3">
                    {companyDetail.data.issues.length === 0 ? (
                      <div className="rounded-2xl border border-dashed border-slate-300 p-4 text-sm text-slate-500">No open issues for this company.</div>
                    ) : companyDetail.data.issues.slice(0, 4).map((issue) => (
                      <div key={issue.id} className="rounded-2xl bg-slate-50 p-4">
                        <div className="flex items-center justify-between gap-3">
                          <p className="font-semibold">{issue.title}</p>
                          <Badge className={issue.severity === "high" ? "bg-rose-100 text-rose-700" : "bg-amber-100 text-amber-700"}>
                            {issue.severity}
                          </Badge>
                        </div>
                        <p className="mt-2 text-sm text-slate-600">{issue.detail}</p>
                        <p className="mt-2 text-sm font-medium text-slate-700">{money(issue.amount)}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="flex h-full min-h-80 items-center justify-center text-slate-500">Select a company to inspect detail.</div>
            )}
          </Card>
        </section>

        <section className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <Card className="p-6">
            <div className="flex items-center gap-3">
              <Building2 className="h-5 w-5 text-teal-700" />
              <h2 className="text-xl font-semibold">Stakeholder Reports</h2>
            </div>
            <div className="mt-5 max-h-[28rem] space-y-4 overflow-auto pr-1">
              {reports.isLoading ? (
                <div className="text-sm text-slate-500">Loading reports...</div>
              ) : reports.data?.length ? reports.data.map((report) => (
                <div key={report.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold">{report.title}</p>
                      <p className="text-sm text-slate-500">{report.report_type}</p>
                    </div>
                    <span className="text-xs text-slate-400">{new Date(report.created_at).toLocaleString()}</span>
                  </div>
                  <p className="mt-3 text-sm leading-6 text-slate-700">{reportPreview(report.report_type, report.content)}</p>
                </div>
              )) : (
                <div className="rounded-2xl border border-dashed border-slate-300 p-4 text-sm text-slate-500">No reports available yet.</div>
              )}
            </div>
            <div className="mt-5 flex flex-wrap gap-3">
              <a
                href={api.financialPackageUrl}
                className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-4 py-2 text-sm font-semibold text-slate-700"
                target="_blank"
                rel="noreferrer"
              >
                <FileText className="h-4 w-4" />
                Open PDF package
              </a>
              <a
                href={api.emailPreviewUrl}
                className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-4 py-2 text-sm font-semibold text-slate-700"
                target="_blank"
                rel="noreferrer"
              >
                <Mail className="h-4 w-4" />
                Open email preview
              </a>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center gap-3">
              <CircleDollarSign className="h-5 w-5 text-teal-700" />
              <h2 className="text-xl font-semibold">Configuration</h2>
            </div>
            <div className="mt-5 space-y-4">
              <div className="rounded-2xl bg-slate-50 p-4">
                <p className="text-xs uppercase tracking-wide text-slate-400">Variance threshold</p>
                <p className="mt-2 text-xl font-semibold">
                  {settings.data?.variance_threshold_pct}% / {money(settings.data?.variance_threshold_amount ?? 0)}
                </p>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <p className="text-xs uppercase tracking-wide text-slate-400">Daily summary hour</p>
                <p className="mt-2 text-xl font-semibold">{settings.data?.daily_summary_hour_utc}:00 UTC</p>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <p className="text-xs uppercase tracking-wide text-slate-400">Notifications</p>
                <p className="mt-2 text-xl font-semibold">{settings.data?.notifications_enabled ? "Enabled" : "Disabled"}</p>
              </div>
            </div>
          </Card>
        </section>
      </div>
    </div>
  );
}
