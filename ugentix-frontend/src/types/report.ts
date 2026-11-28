import type { DetectedIssue, SimulationStatus } from './application';
import type { AgentFeedback, AgentFeedbackMessage, AgentAction, AgentRunStatus, JourneyStep, PerformanceMetric, SimulationListItem } from './simulation';
import type { TestConfiguration } from './test';

/** Testing Report, draft structure from INTERFACES.md section 2.8. */
export interface TestingReport {
  report_id: string;
  test_id: string;
  /** Tentative values. */
  simulation_status: SimulationStatus;
  detected_issues: DetectedIssue[];
  performance_metrics: PerformanceMetric[];
  agent_feedback: AgentFeedback[];
  /** ISO 8601. */
  generated_at: string;
}

/** PROPOSED list row: the draft report plus the links the UI needs. */
export interface ReportListItem extends TestingReport {
  simulation_id: string;
  application_id: string;
  application_name: string;
}

/** PROPOSED: an issue with the context the list needs. */
export interface IssueListItem extends DetectedIssue {
  application_name: string;
}

export interface IssueDetails {
  issue: DetectedIssue;
  application_name: string;
  target_url: string;
  simulation: SimulationListItem;
  /**
   * Evidence is not part of the draft Detected Issue structure and no source records any,
   * so this is always empty until the backend defines it.
   */
  evidence: string[];
  /** Steps taken by the related agent in the related simulation. The draft has no step-to-issue link. */
  related_steps: JourneyStep[];
  /** Demo recommendation, or null when none is available. */
  recommendation: string | null;
}

/** PROPOSED: everything the report details page shows. The first fields are the draft Testing Report (2.8). */
export interface ReportDetails extends ReportListItem {
  test_configuration: TestConfiguration;
  agent_run_status: Record<string, AgentRunStatus>;
  actions: AgentAction[];
  journey_steps: JourneyStep[];
  /** Feedback with display fields, for the chat view. */
  feedback_messages: AgentFeedbackMessage[];
  /** Demo recommendations per issue. Empty when none are available. */
  recommendations: { issue_id: string; text: string }[];
  /** From the AI Engine's Report Generator (null for demo runs and mock data). */
  summary?: ReportSummary | null;
}

export interface ReportSummary {
  health_score: number;
  issues_by_severity: { high: number; medium: number; low: number };
  issues_by_type: Record<string, number>;
  pages_visited: number;
  pages: string[];
  actions_by_agent: Record<string, { total: number; failed: number }>;
  recommendations: { issue_type: string; text: string; issue_count: number }[];
  notes: string[];
  /** Present on AI Engine runs: which AI mode ran (LLM or rule-based) and how many model calls it used. */
  llm?: {
    mode: 'llm' | 'rule_based';
    provider: string;
    model: string;
    analysis_model: string;
    reason: string;
    calls: number;
    failures: number;
    fallback_steps: number;
    prompt_tokens: number;
    completion_tokens: number;
    max_calls: number;
    budget_exhausted: boolean;
  };
  /** Written by the LLM report writer when a model is configured. */
  executive_summary?: string;
  site_overview?: string;
  top_priorities?: { issue_id: string; title: string; why: string; fix: string }[];
}
