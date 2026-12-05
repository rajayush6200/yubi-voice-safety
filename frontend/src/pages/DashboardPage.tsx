import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { ShieldCheck, AlertTriangle, ShieldAlert, Activity, Clock, FileCheck } from "lucide-react";
import { api } from "../services/api";
import type { DashboardMetrics } from "../types";
import { StatusBadge } from "../components/StatusBadge";

interface Props {
  onSelectConversation: (id: string) => void;
}

export const DashboardPage: React.FC<Props> = ({ onSelectConversation }) => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getDashboard().then(setMetrics).catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
        Failed to load dashboard metrics: {error}
      </div>
    );
  }
  if (!metrics) {
    return <div className="text-sm text-slate-500">Loading telemetry...</div>;
  }

  const categoryData = Object.entries(metrics.category_breakdown).map(([name, count]) => ({
    name: name.replace(/_/g, " "),
    count,
  }));

  const severityData = Object.entries(metrics.severity_breakdown).map(([name, count]) => ({
    name,
    count,
  }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <KpiCard
          title="Total Evaluated"
          value={metrics.total_conversations}
          icon={<FileCheck className="w-4 h-4 text-slate-600" />}
        />
        <KpiCard
          title="Safe Calls"
          value={metrics.safe_conversations}
          icon={<ShieldCheck className="w-4 h-4 text-emerald-600" />}
          accent="text-emerald-700"
        />
        <KpiCard
          title="Flagged Calls"
          value={metrics.flagged_conversations}
          icon={<AlertTriangle className="w-4 h-4 text-amber-600" />}
          accent="text-amber-700"
        />
        <KpiCard
          title="Critical Violations"
          value={metrics.critical_violations}
          icon={<ShieldAlert className="w-4 h-4 text-red-600" />}
          accent="text-red-700"
        />
        <KpiCard
          title="Avg Risk Score"
          value={metrics.average_risk_score.toFixed(1)}
          icon={<Activity className="w-4 h-4 text-indigo-600" />}
        />
        <KpiCard
          title="Avg Latency"
          value={`${metrics.avg_processing_latency_ms.toFixed(2)} ms`}
          icon={<Clock className="w-4 h-4 text-sky-600" />}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">
            Violation Category Distribution
          </h3>
          <div className="h-64">
            {categoryData.length === 0 ? (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                No violations recorded yet
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryData} layout="vertical" margin={{ left: 30, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fontSize: 12 }} />
                  <YAxis dataKey="name" type="category" width={130} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#1e293b" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">
            Severity & Processing Status
          </h3>
          <div className="h-44">
            {severityData.length === 0 ? (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                No severity data
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={severityData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#dc2626" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
          <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap gap-3">
            {Object.entries(metrics.status_breakdown).map(([st, cnt]) => (
              <div key={st} className="flex items-center gap-1.5 text-xs text-slate-600">
                <StatusBadge value={st} />
                <span className="font-semibold text-slate-800">{cnt}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-800">Recent Evaluation Activity</h3>
          <span className="text-xs text-slate-500">Click a row to inspect transcript & invariants</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Conversation ID</th>
                <th className="px-4 py-2.5">Agent</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Risk Score</th>
                <th className="px-4 py-2.5">Severity</th>
                <th className="px-4 py-2.5">Violations</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {metrics.recent_evaluations.map((item) => (
                <tr
                  key={item.id}
                  onClick={() => onSelectConversation(item.id)}
                  className="hover:bg-slate-50 cursor-pointer"
                >
                  <td className="px-4 py-2.5 font-mono text-xs text-slate-800">
                    {item.external_conversation_id}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{item.agent_id}</td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={item.evaluation_status} />
                  </td>
                  <td className="px-4 py-2.5 font-semibold text-slate-800">
                    {item.overall_risk_score?.toFixed(1) ?? "-"}
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={item.highest_severity} />
                  </td>
                  <td className="px-4 py-2.5 text-slate-700">{item.violation_count ?? 0}</td>
                </tr>
              ))}
              {metrics.recent_evaluations.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-slate-400 text-sm">
                    No conversations evaluated yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

const KpiCard: React.FC<{
  title: string;
  value: string | number;
  icon: React.ReactNode;
  accent?: string;
}> = ({ title, value, icon, accent = "text-slate-900" }) => (
  <div className="bg-white border border-slate-200 rounded-lg p-4">
    <div className="flex items-center justify-between text-xs text-slate-500 mb-1.5">
      <span>{title}</span>
      {icon}
    </div>
    <div className={`text-xl font-bold ${accent}`}>{value}</div>
  </div>
);
