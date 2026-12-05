import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Policy } from "../types";

export const PoliciesPage: React.FC = () => {
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    api.listPolicies().then(setPolicies).catch((e) => setError(e.message));
  };

  useEffect(() => {
    load();
  }, []);

  const toggleActive = async (policy: Policy) => {
    try {
      const updated = await api.updatePolicy(policy.id, { is_active: !policy.is_active });
      setPolicies((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    }
  };

  const changeSeverity = async (policy: Policy, severity: string) => {
    try {
      const updated = await api.updatePolicy(policy.id, { severity });
      setPolicies((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    }
  };

  return (
    <div className="space-y-4">
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded text-xs text-red-700">{error}</div>
      )}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-800">
              Configurable Safety & Compliance Policies ({policies.length})
            </h3>
            <p className="text-xs text-slate-500">
              Changes take effect immediately on subsequent evaluations and update the evaluation policy version fingerprint.
            </p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Policy ID</th>
                <th className="px-4 py-2.5">Name & Description</th>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-4 py-2.5">Version</th>
                <th className="px-4 py-2.5">Severity</th>
                <th className="px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {policies.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-900">
                    {p.id}
                  </td>
                  <td className="px-4 py-3 max-w-md">
                    <div className="font-medium text-slate-800 text-xs">{p.name}</div>
                    <div className="text-xs text-slate-500 mt-0.5">{p.description}</div>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {p.category.replace(/_/g, " ")}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">v{p.version}</td>
                  <td className="px-4 py-3">
                    <select
                      value={p.severity}
                      onChange={(e) => changeSeverity(p, e.target.value)}
                      className="text-xs border border-slate-300 rounded px-2 py-1 bg-white"
                    >
                      <option value="critical">critical</option>
                      <option value="high">high</option>
                      <option value="medium">medium</option>
                      <option value="low">low</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => toggleActive(p)}
                      className={`px-2.5 py-1 rounded text-xs font-medium border ${
                        p.is_active
                          ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                          : "bg-slate-100 text-slate-500 border-slate-200"
                      }`}
                    >
                      {p.is_active ? "Active" : "Disabled"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
