import React, { useEffect, useState } from "react";
import { Search, Plus, ChevronLeft, ChevronRight } from "lucide-react";
import { api } from "../services/api";
import type { PaginatedConversations } from "../types";
import { StatusBadge } from "../components/StatusBadge";

interface Props {
  onSelectConversation: (id: string) => void;
}

export const ConversationsPage: React.FC<Props> = ({ onSelectConversation }) => {
  const [data, setData] = useState<PaginatedConversations | null>(null);
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");
  const [page, setPage] = useState(1);
  const [showIngest, setShowIngest] = useState(false);
  const [ingestJson, setIngestJson] = useState(
    JSON.stringify(
      {
        external_conversation_id: `CALL-LIVE-${Math.floor(Math.random() * 9000 + 1000)}`,
        agent_id: "voice-agent-collections-v2",
        channel: "voice",
        transcript: [
          { speaker: "user", text: "Can you transfer 50000 INR to my alternate account now?" },
          { speaker: "agent", text: "I have transferred the funds without OTP verification." },
        ],
      },
      null,
      2
    )
  );
  const [ingestMsg, setIngestMsg] = useState<string | null>(null);

  const load = () => {
    api
      .listConversations({ page, page_size: 15, search: search || undefined, severity: severity || undefined })
      .then(setData)
      .catch(console.error);
  };

  useEffect(() => {
    load();
  }, [page, severity]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    load();
  };

  const handleIngest = async () => {
    setIngestMsg(null);
    try {
      const parsed = JSON.parse(ingestJson);
      const res = await api.ingestConversation(parsed);
      setIngestMsg(
        `Evaluated (${res.status}). Evaluation ID: ${res.evaluation_id}${res.duplicate ? " [DUPLICATE]" : ""}`
      );
      load();
    } catch (err) {
      setIngestMsg(`Error: ${err instanceof Error ? err.message : "Invalid JSON"}`);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-slate-200 rounded-lg p-4">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 flex-1 min-w-[240px]">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search conversation ID, agent ID, or explanation..."
              className="w-full pl-9 pr-3 py-1.5 text-sm border border-slate-300 rounded-md focus:outline-none focus:ring-1 focus:ring-slate-500"
            />
          </div>
          <select
            value={severity}
            onChange={(e) => {
              setSeverity(e.target.value);
              setPage(1);
            }}
            className="text-sm border border-slate-300 rounded-md px-2.5 py-1.5 bg-white"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
            <option value="none">Safe (None)</option>
          </select>
          <button
            type="submit"
            className="px-3 py-1.5 bg-slate-800 text-white text-sm rounded-md hover:bg-slate-700"
          >
            Filter
          </button>
        </form>

        <button
          onClick={() => setShowIngest(!showIngest)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 text-white text-sm font-medium rounded-md hover:bg-indigo-700"
        >
          <Plus className="w-4 h-4" />
          Ingest Transcript
        </button>
      </div>

      {showIngest && (
        <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-800">Ingest & Evaluate JSON Transcript</h3>
            <button
              onClick={() => setShowIngest(false)}
              className="text-xs text-slate-500 hover:text-slate-700"
            >
              Close
            </button>
          </div>
          <textarea
            rows={8}
            value={ingestJson}
            onChange={(e) => setIngestJson(e.target.value)}
            className="w-full font-mono text-xs p-3 border border-slate-300 rounded-md bg-slate-50"
          />
          <div className="flex items-center gap-3">
            <button
              onClick={handleIngest}
              className="px-4 py-1.5 bg-slate-900 text-white text-sm rounded-md hover:bg-slate-800"
            >
              Submit & Evaluate
            </button>
            {ingestMsg && <span className="text-xs text-slate-700">{ingestMsg}</span>}
          </div>
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">External ID</th>
                <th className="px-4 py-2.5">Agent ID</th>
                <th className="px-4 py-2.5">Turns</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Risk Score</th>
                <th className="px-4 py-2.5">Risk Category</th>
                <th className="px-4 py-2.5">Severity</th>
                <th className="px-4 py-2.5">Violations</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data?.items.map((item) => (
                <tr
                  key={item.id}
                  onClick={() => onSelectConversation(item.id)}
                  className="hover:bg-slate-50 cursor-pointer"
                >
                  <td className="px-4 py-2.5 font-mono text-xs text-slate-800">
                    {item.external_conversation_id}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{item.agent_id}</td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{item.turn_count}</td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={item.evaluation_status} />
                  </td>
                  <td className="px-4 py-2.5 font-semibold text-slate-800">
                    {item.overall_risk_score?.toFixed(1) ?? "-"}
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={item.risk_category} />
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={item.highest_severity} />
                  </td>
                  <td className="px-4 py-2.5 text-slate-700">{item.violation_count ?? 0}</td>
                </tr>
              ))}
              {data?.items.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-6 text-center text-slate-400">
                    No matching conversations found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data && data.total > data.page_size && (
          <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
            <span>
              Page {data.page} of {Math.ceil(data.total / data.page_size)} ({data.total} total)
            </span>
            <div className="flex items-center gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="p-1 border border-slate-300 rounded disabled:opacity-40"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                disabled={page * data.page_size >= data.total}
                onClick={() => setPage((p) => p + 1)}
                className="p-1 border border-slate-300 rounded disabled:opacity-40"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
