import type { Activity, Company, CompanyDetail, Overview, Report, Settings } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api";

async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) {
    throw new Error(`Request failed for ${path}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  overview: () => request<Overview>("/overview"),
  companies: () => request<Company[]>("/companies"),
  company: (slug: string) => request<CompanyDetail>(`/companies/${slug}`),
  activities: () => request<Activity[]>("/activities?limit=30"),
  reports: () => request<Report[]>("/reports"),
  settings: () => request<Settings>("/settings"),
  runClose: () =>
    fetch(`${API_BASE}/admin/run-close`, { method: "POST" }).then(async (response) => {
      if (!response.ok) {
        throw new Error("Failed to start close cycle");
      }
      return response.json() as Promise<{ status: string }>;
    }),
  varianceExportUrl: `${API_BASE}/exports/variances.csv`,
  financialPackageUrl: `${API_BASE}/exports/financial-package.pdf`,
  emailPreviewUrl: `${API_BASE}/reports/email-preview`,
};
