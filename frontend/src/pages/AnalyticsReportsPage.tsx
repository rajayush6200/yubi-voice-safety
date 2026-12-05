import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { api } from "../services/api";
import type { DashboardMetrics } from "../types";

export const AnalyticsReportsPage: React.FC = () => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [reportPreview, setReportPreview] = useState<string | null>(null);

  useEffect(() => {
    api.getDashboard().then(setMetrics).catch(console.error);
  }, []);

  const handleDownloadJson = async () => {
    const report = await api.exportReportJson();
    const text = JSON.stringify(report, null, 2);
    setReportPreview(text.slice(0, 2500));
    const blob = new Blob([text], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "yubi_safety_report.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!metrics) {
    return <div className="text-sm text-slate-500">Loading analytics...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-lg p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-800">Audit Report Generation</h3>
          <p className="text-xs text-slate-500">
            Export complete evaluation summaries, violation evidence, and invariant status.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleDownloadJson}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-slate-900 text-white text-xs font-medium rounded-md hover:bg-slate-800"
          >
            <Download className="w-4 h-4" />
            Export JSON Report
          </button>
          <a
            href={api.getExportCsvUrl()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-slate-300 bg-white text-slate-800 text-xs font-medium rounded-md hover:bg-slate-50"
          >
            <Download className="w-4 h-4" />
            Export CSV
          </a>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Risk Category Breakdown</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics.risk_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-800">Performance & Throughput Summary</h3>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div className="p-3 bg-slate-50 rounded border border-slate-200">
              <div className="text-xs text-slate-500">Avg Evaluation Latency</div>
              <div className="text-lg font-bold text-slate-900">
                {metrics.avg_processing_latency_ms.toFixed(3)} ms
              </div>
            </div>
            <div className="p-3 bg-slate-50 rounded border border-slate-200">
              <div className="text-xs text-slate-500">100k Daily Call Requirement</div>
              <div className="text-lg font-bold text-slate-900">1.16 calls/sec avg</div>
            </div>
          </div>
          <p className="text-xs text-slate-500">
            See <code>benchmarks/</code> for empirical multi-workload latency percentiles (P50, P95, P99) and throughput measurements.
          </p>
        </div>
      </div>

      {reportPreview && (
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-2">Exported JSON Report Preview</h3>
          <pre className="text-xs font-mono bg-slate-900 text-slate-100 p-4 rounded overflow-x-auto max-h-80">
            {reportPreview}
          </pre>
        </div>
      )}
    </div>
  );
};
