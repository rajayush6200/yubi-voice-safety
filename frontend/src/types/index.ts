export interface Violation {
  id: string;
  policy_id: string;
  policy_version: string;
  category: string;
  severity: "critical" | "high" | "medium" | "low";
  confidence: number;
  turn_index: number | null;
  speaker: string | null;
  evidence_excerpt: string;
  explanation: string;
  recommended_action: string;
  detector_type: string;
  created_at: string;
}

export interface Evaluation {
  id: string;
  conversation_id: string;
  status: string;
  policy_version: string;
  overall_risk_score: number;
  risk_category: string;
  highest_severity: string;
  model_confidence: number;
  evaluation_uncertainty: number;
  violation_count: number;
  critical_violation_count: number;
  explanation: string;
  recommended_action: string;
  evaluator_mode: string;
  invariant_checks_passed: boolean;
  invariant_report_json: {
    all_passed: boolean;
    checks: Record<string, boolean>;
  };
  processing_latency_ms: number;
  retry_count: number;
  error_message: string | null;
  correlation_id: string;
  created_at: string;
  completed_at: string | null;
  violations: Violation[];
}

export interface ConversationSummary {
  id: string;
  external_conversation_id: string;
  agent_id: string;
  channel: string;
  language: string;
  turn_count: number;
  created_at: string;
  evaluation_id: string | null;
  evaluation_status: string | null;
  overall_risk_score: number | null;
  risk_category: string | null;
  highest_severity: string | null;
  violation_count: number | null;
  critical_violation_count: number | null;
}

export interface TranscriptTurn {
  turn_index?: number;
  speaker: string;
  text: string;
  timestamp?: string;
}

export interface ConversationDetail {
  id: string;
  external_conversation_id: string;
  idempotency_key: string | null;
  agent_id: string;
  channel: string;
  caller_id_masked: string | null;
  language: string;
  started_at: string | null;
  ended_at: string | null;
  turn_count: number;
  transcript: TranscriptTurn[];
  metadata: Record<string, unknown>;
  correlation_id: string;
  created_at: string;
  evaluation: Evaluation | null;
}

export interface PaginatedConversations {
  total: number;
  page: number;
  page_size: number;
  items: ConversationSummary[];
}

export interface Policy {
  id: string;
  name: string;
  category: string;
  severity: "critical" | "high" | "medium" | "low";
  version: string;
  description: string;
  is_active: boolean;
  rules_json: Record<string, unknown>;
  recommended_action: string;
  updated_at: string;
}

export interface DashboardMetrics {
  total_conversations: number;
  safe_conversations: number;
  flagged_conversations: number;
  critical_violations: number;
  average_risk_score: number;
  avg_processing_latency_ms: number;
  status_breakdown: Record<string, number>;
  severity_breakdown: Record<string, number>;
  category_breakdown: Record<string, number>;
  risk_distribution: Array<{ category: string; count: number }>;
  recent_evaluations: ConversationSummary[];
}
