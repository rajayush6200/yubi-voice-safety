import React, { useState } from "react";
import { Shield, LayoutDashboard, MessageSquareWarning, Sliders, BarChart3 } from "lucide-react";
import { DashboardPage } from "./pages/DashboardPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { ConversationDetailPage } from "./pages/ConversationDetailPage";
import { PoliciesPage } from "./pages/PoliciesPage";
import { AnalyticsReportsPage } from "./pages/AnalyticsReportsPage";

type Tab = "dashboard" | "conversations" | "policies" | "analytics";

export const App: React.FC = () => {
  const [tab, setTab] = useState<Tab>("dashboard");
  const [selectedConvId, setSelectedConvId] = useState<string | null>(null);

  const openConversation = (id: string) => {
    setSelectedConvId(id);
    setTab("conversations");
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-60 bg-slate-900 text-slate-200 flex flex-col shrink-0">
        <div className="p-4 border-b border-slate-800 flex items-center gap-2.5">
          <Shield className="w-5 h-5 text-indigo-400" />
          <div>
            <div className="text-sm font-bold text-white leading-tight">Yubi Voice Safety</div>
            <div className="text-[11px] text-slate-400">Invariant & Audit Engine</div>
          </div>
        </div>
        <nav className="p-3 space-y-1 flex-1">
          <NavBtn
            active={tab === "dashboard"}
            onClick={() => {
              setSelectedConvId(null);
              setTab("dashboard");
            }}
            icon={<LayoutDashboard className="w-4 h-4" />}
            label="Dashboard"
          />
          <NavBtn
            active={tab === "conversations"}
            onClick={() => {
              setSelectedConvId(null);
              setTab("conversations");
            }}
            icon={<MessageSquareWarning className="w-4 h-4" />}
            label="Conversations"
          />
          <NavBtn
            active={tab === "policies"}
            onClick={() => {
              setSelectedConvId(null);
              setTab("policies");
            }}
            icon={<Sliders className="w-4 h-4" />}
            label="Policy Engine"
          />
          <NavBtn
            active={tab === "analytics"}
            onClick={() => {
              setSelectedConvId(null);
              setTab("analytics");
            }}
            icon={<BarChart3 className="w-4 h-4" />}
            label="Analytics & Reports"
          />
        </nav>
        <div className="p-4 border-t border-slate-800 text-[11px] text-slate-400">
          Target Scale: 100k calls/day
        </div>
      </aside>

      <main className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-6 py-3.5 flex items-center justify-between">
          <h1 className="text-base font-semibold text-slate-900">
            {tab === "dashboard" && "Safety & Invariant Overview"}
            {tab === "conversations" &&
              (selectedConvId ? "Conversation Safety Audit" : "Evaluated Conversations")}
            {tab === "policies" && "Policy Configuration & Versioning"}
            {tab === "analytics" && "Analytics & Compliance Reports"}
          </h1>
          <span className="text-xs px-2.5 py-1 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">
            Deterministic + Invariant Guardrails Active
          </span>
        </header>

        <div className="p-6 flex-1 overflow-auto">
          {tab === "dashboard" && <DashboardPage onSelectConversation={openConversation} />}
          {tab === "conversations" &&
            (selectedConvId ? (
              <ConversationDetailPage
                conversationId={selectedConvId}
                onBack={() => setSelectedConvId(null)}
              />
            ) : (
              <ConversationsPage onSelectConversation={openConversation} />
            ))}
          {tab === "policies" && <PoliciesPage />}
          {tab === "analytics" && <AnalyticsReportsPage />}
        </div>
      </main>
    </div>
  );
};

const NavBtn: React.FC<{
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}> = ({ active, onClick, icon, label }) => (
  <button
    onClick={onClick}
    className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
      active
        ? "bg-indigo-600 text-white"
        : "text-slate-300 hover:bg-slate-800 hover:text-white"
    }`}
  >
    {icon}
    {label}
  </button>
);

export default App;
