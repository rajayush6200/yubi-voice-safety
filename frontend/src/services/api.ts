import type {
  ConversationDetail,
  DashboardMetrics,
  PaginatedConversations,
  Policy,
} from "../types";

const API_BASE = "/api/v1";

function getHeaders(): HeadersInit {
  const token = localStorage.getItem("yubi_token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...getHeaders(),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  getDashboard: () => request<DashboardMetrics>("/analytics/dashboard"),

  listConversations: (params: {
    page?: number;
    page_size?: number;
    search?: string;
    risk_category?: string;
    severity?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    if (params.search) qs.set("search", params.search);
    if (params.risk_category) qs.set("risk_category", params.risk_category);
    if (params.severity) qs.set("severity", params.severity);
    if (params.status) qs.set("status", params.status);
    return request<PaginatedConversations>(`/conversations?${qs.toString()}`);
  },

  getConversation: (id: string) =>
    request<ConversationDetail>(`/conversations/${encodeURIComponent(id)}`),

  ingestConversation: (payload: unknown) =>
    request<{ conversation_id: string; evaluation_id: string; status: string; duplicate: boolean }>(
      "/conversations/ingest?async_mode=false",
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  listPolicies: () => request<Policy[]>("/policies"),

  updatePolicy: (id: string, payload: { is_active?: boolean; severity?: string }) =>
    request<Policy>(`/policies/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  exportReportJson: () => request<Record<string, unknown>>("/reports/export?format=json"),

  getExportCsvUrl: () => `${API_BASE}/reports/export?format=csv`,
};
