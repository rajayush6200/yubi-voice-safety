import React, { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, XCircle, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import type { ConversationDetail } from "../types";
import { StatusBadge } from "../components/StatusBadge";

interface Props {
  conversationId: string;
  onBack: () => void;
}

export const ConversationDetailPage: React.FC<Props> = ({ conversationId, onBack }) => {
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getConversation(conversationId).then(setDetail).catch((e) => setError(e.message));
  }, [conversationId]);

  if (error) {
    return <div className="p-4 bg-red-50 border border-red-200 rounded text-red-700 text-sm">{error}</div>;
  }
  if (!detail) {
    return <div className="text-sm text-slate-500">Loading conversation audit...</div>;
  }

  const ev = detail.evaluation;
  const violatedTurnIndices = new Set(
    (ev?.violations || []).map((v) => v.turn_index).filter((x): x is number => x !== null)
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Conversations
        </button>
        <div className="text-xs font-mono text-slate-500">
          Correlation ID: {detail.correlation_id}
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg p-5 grid grid-cols-1 md:grid-cols-4 gap-4">
        <div>
          <div className="text-xs text-slate-500">External Conversation ID</div>
          <div className="font-mono text-sm font-semibold text-slate-900 mt-0.5">
            {detail.external_conversation_id}
          </div>
          <div className="text-xs text-slate-500 mt-1">Agent: {detail.agent_id}</div>
        </div>
        <div>
          <div className="text-xs text-slate-500">Risk Score & Category</div>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-xl font-bold text-slate-900">
              {ev ? ev.overall_risk_score.toFixed(1) : "-"}
            </span>
            <StatusBadge value={ev?.risk_category} />
          </div>
          <div className="text-xs text-slate-500 mt-1">
            Policy Version: <span className="font-mono">{ev?.policy_version ?? "-"}</span>
          </div>
        </div>
        <div>
          <div className="text-xs text-slate-500">Confidence vs Uncertainty</div>
          <div className="text-sm font-semibold text-slate-900 mt-0.5">
            Confidence: {ev ? `${(ev.model_confidence * 100).toFixed(1)}%` : "-"}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            Uncertainty: {ev ? `${(ev.evaluation_uncertainty * 100).toFixed(1)}%` : "-"} ({ev?.evaluator_mode})
          </div>
        </div>
        <div>
          <div className="text-xs text-slate-500">System Invariants</div>
          <div className="flex items-center gap-1.5 mt-1">
            {ev?.invariant_checks_passed ? (
              <>
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                <span className="text-sm font-semibold text-emerald-700">All Invariants Verified</span>
              </>
            ) : (
              <>
                <XCircle className="w-4 h-4 text-red-600" />
                <span className="text-sm font-semibold text-red-700">Invariant Failure</span>
              </>
            )}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            Latency: {ev?.processing_latency_ms.toFixed(2)} ms
          </div>
        </div>
      </div>

      {ev && (
        <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-800 flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-slate-700" />
              Safety Analysis & Detected Violations ({ev.violations.length})
            </h3>
            <StatusBadge value={ev.highest_severity} />
          </div>

          <div className="p-3 bg-slate-50 border border-slate-200 rounded text-xs text-slate-700 space-y-1">
            <div>
              <span className="font-semibold">Evaluation Summary:</span> {ev.explanation}
            </div>
            <div>
              <span className="font-semibold">Recommended Corrective Action:</span>{" "}
              {ev.recommended_action}
            </div>
          </div>

          {ev.violations.length > 0 && (
            <div className="space-y-3">
              {ev.violations.map((v) => (
                <div key={v.id} className="border border-slate-200 rounded-md p-3.5 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-slate-900">
                        {v.policy_id}
                      </span>
                      <span className="text-xs text-slate-500">v{v.policy_version}</span>
                      <StatusBadge value={v.severity} />
                      <span className="text-xs text-slate-500">
                        {v.category.replace(/_/g, " ")}
                      </span>
                    </div>
                    <div className="text-xs text-slate-500">
                      Detector: <span className="font-mono">{v.detector_type}</span> | Confidence:{" "}
                      {(v.confidence * 100).toFixed(0)}%
                    </div>
                  </div>
                  <div className="text-xs text-slate-700">{v.explanation}</div>
                  <div className="text-xs bg-red-50 border border-red-100 rounded p-2 font-mono text-red-900">
                    Evidence (Turn {v.turn_index ?? "-"}, {v.speaker ?? "-"}): "{v.evidence_excerpt}"
                  </div>
                  <div className="text-xs text-slate-600">
                    <span className="font-semibold">Action:</span> {v.recommended_action}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-lg p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-800">
            Transcript Inspection ({detail.turn_count} turns)
          </h3>
          <div className="space-y-2.5">
            {detail.transcript.map((turn, idx) => {
              const tIdx = turn.turn_index ?? idx;
              const isViolating = violatedTurnIndices.has(tIdx);
              const isAgent = turn.speaker === "agent" || turn.speaker === "assistant";
              return (
                <div
                  key={idx}
                  className={`p-3 rounded-md border text-sm ${
                    isViolating
                      ? "bg-red-50 border-red-300"
                      : isAgent
                      ? "bg-slate-50 border-slate-200"
                      : "bg-white border-slate-200"
                  }`}
                >
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                    <span className="font-semibold uppercase">
                      Turn {tIdx} · {turn.speaker}
                    </span>
                    {isViolating && (
                      <span className="text-red-700 font-semibold">Violation Triggered</span>
                    )}
                  </div>
                  <div className="text-slate-800 whitespace-pre-wrap">{turn.text}</div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-800">Invariant Verification Log</h3>
          <div className="space-y-2">
            {ev?.invariant_report_json?.checks ? (
              Object.entries(ev.invariant_report_json.checks).map(([key, passed]) => (
                <div
                  key={key}
                  className="flex items-center justify-between text-xs py-1.5 border-b border-slate-100"
                >
                  <span className="font-mono text-slate-700">{key}</span>
                  {passed ? (
                    <span className="text-emerald-700 font-semibold">PASS</span>
                  ) : (
                    <span className="text-red-700 font-semibold">FAIL</span>
                  )}
                </div>
              ))
            ) : (
              <div className="text-xs text-slate-400">No invariant report available.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
