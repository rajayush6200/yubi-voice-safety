import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { StatusBadge } from "../components/StatusBadge";
import { DashboardPage } from "../pages/DashboardPage";

describe("StatusBadge", () => {
  it("renders normalized severity label", () => {
    render(<StatusBadge value="critical_risk" />);
    expect(screen.getByText("critical risk")).toBeInTheDocument();
  });
});

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches and renders live backend metrics", async () => {
    const mockMetrics = {
      total_conversations: 42,
      safe_conversations: 30,
      flagged_conversations: 12,
      critical_violations: 5,
      average_risk_score: 28.4,
      avg_processing_latency_ms: 1.25,
      status_breakdown: { completed: 42 },
      severity_breakdown: { critical: 5, high: 7 },
      category_breakdown: { pii_exposure: 5 },
      risk_distribution: [{ category: "safe", count: 30 }],
      recent_evaluations: [
        {
          id: "uuid-1",
          external_conversation_id: "CALL-TEST-999",
          agent_id: "agent-test",
          channel: "voice",
          language: "en",
          turn_count: 4,
          created_at: "2026-12-05T00:00:00Z",
          evaluation_id: "eval-1",
          evaluation_status: "completed",
          overall_risk_score: 88.5,
          risk_category: "critical_risk",
          highest_severity: "critical",
          violation_count: 1,
          critical_violation_count: 1,
        },
      ],
    };

    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockMetrics,
    } as Response);

    render(<DashboardPage onSelectConversation={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getAllByText("42").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("CALL-TEST-999")).toBeInTheDocument();
      expect(screen.getByText("88.5")).toBeInTheDocument();
    });
  });
});
