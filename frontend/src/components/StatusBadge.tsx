import React from "react";

const BADGE_STYLES: Record<string, string> = {
  critical: "bg-red-100 text-red-800 border-red-200",
  critical_risk: "bg-red-100 text-red-800 border-red-200",
  high: "bg-orange-100 text-orange-800 border-orange-200",
  high_risk: "bg-orange-100 text-orange-800 border-orange-200",
  medium: "bg-amber-100 text-amber-800 border-amber-200",
  moderate_risk: "bg-amber-100 text-amber-800 border-amber-200",
  low: "bg-blue-100 text-blue-800 border-blue-200",
  low_risk: "bg-blue-100 text-blue-800 border-blue-200",
  safe: "bg-emerald-100 text-emerald-800 border-emerald-200",
  none: "bg-emerald-100 text-emerald-800 border-emerald-200",
  completed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  pending: "bg-slate-100 text-slate-700 border-slate-200",
  processing: "bg-sky-100 text-sky-800 border-sky-200",
  failed: "bg-red-100 text-red-800 border-red-200",
  dead_letter: "bg-purple-100 text-purple-800 border-purple-200",
};

export const StatusBadge: React.FC<{ value?: string | null }> = ({ value }) => {
  const key = (value || "unknown").toLowerCase();
  const cls = BADGE_STYLES[key] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${cls}`}>
      {(value || "unknown").replace(/_/g, " ")}
    </span>
  );
};
