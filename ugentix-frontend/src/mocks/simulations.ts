import { agentIdFor, getAgentByType } from '../config/agentDetails';
import type { AgentType } from '../config/agents';
import type { DetectedIssue } from '../types/application';
import type {
  AgentAction, AgentFeedbackMessage, AgentRunStatus, JourneyStep, PerformanceMetric,
} from '../types/simulation';
import type { SimulationSummary } from '../types/application';

/**
 * DEMO DATA ONLY. Generated deterministically from the Group 5 demo simulations.
 * Nothing here is real agent output: the agents are not implemented and there is no backend.
 */
const EX: AgentType = 'ExplorerAgent';
const GO: AgentType = 'GoalOrientedAgent';
const FR: AgentType = 'FrustratedAgent';
const AC: AgentType = 'AccessibilityAgent';

export const SIM_AGENTS: Record<string, AgentType[]> = {
  sim_001: [EX, GO, FR, AC], sim_002: [EX, GO, FR], sim_003: [EX, GO, FR, AC], sim_004: [EX, GO, FR, AC],
  sim_005: [GO, FR], sim_006: [EX, GO, FR], sim_007: [EX, GO, FR, AC], sim_008: [AC],
  sim_009: [EX, AC], sim_010: [EX, GO, FR], sim_011: [EX, GO],
};

export const SIM_GOALS: Record<string, string[]> = {
  default: ['Find the contact page', 'Complete the main task of the application'],
};

const PATHS = ['/', '/products', '/about', '/contact', '/checkout'];
const addSeconds = (iso: string, s: number) => new Date(new Date(iso).getTime() + s * 1000).toISOString();
const urlFor = (base: string, i: number) => base.replace(/\/$/, '') + PATHS[i % PATHS.length];

interface Template { type: string; text: string }
const TEMPLATES: Record<AgentType, Template[]> = {
  ExplorerAgent: [
    { type: 'navigation', text: 'Opened a page from the main menu' },
    { type: 'click', text: 'Followed a link to another section' },
    { type: 'navigation', text: 'Visited a page not linked from the home page' },
    { type: 'click', text: 'Opened a feature page' },
  ],
  GoalOrientedAgent: [
    { type: 'navigation', text: 'Started the configured workflow' },
    { type: 'input', text: 'Filled in a form field' },
    { type: 'click', text: 'Submitted the form' },
    { type: 'click', text: 'Checked the final step of the goal' },
  ],
  FrustratedAgent: [
    { type: 'click', text: 'Tried an action quickly' },
    { type: 'click', text: 'Repeated the same action' },
    { type: 'click', text: 'Tried the action a third time' },
    { type: 'navigation', text: 'Went back and tried another route' },
  ],
  AccessibilityAgent: [
    { type: 'keyboard_navigation', text: 'Moved through the page with the Tab key' },
    { type: 'label_check', text: 'Checked a form field for a label' },
    { type: 'keyboard_navigation', text: 'Reached a button with the keyboard' },
    { type: 'label_check', text: 'Checked an image for a text alternative' },
  ],
};

export function buildTimeline(sim: SimulationSummary, base: string, types: AgentType[]) {
  const perAgent = sim.simulation_status === 'completed' ? 4 : sim.simulation_status === 'queued' ? 0 : 2;
  const actions: AgentAction[] = [];
  const steps: JourneyStep[] = [];
  let tick = 0;
  for (let k = 0; k < perAgent; k += 1) {
    types.forEach((type, a) => {
      tick += 1;
      const t = TEMPLATES[type][k % TEMPLATES[type].length];
      const failed = (sim.simulation_status === 'failed' && k === perAgent - 1) || (type === FR && k === 2 && sim.issue_count > 0);
      const ts = addSeconds(sim.started_at, tick * 40);
      const id = `${sim.simulation_id}_${a}_${k}`;
      const page = urlFor(base, a + k);
      actions.push({
        action_id: `action_${id}`, agent_id: agentIdFor(type), action_type: t.type, page_url: page, timestamp: ts,
        action_result: failed ? 'failure' : 'success',
        ...(failed ? { error_info: { error_code: 'ELEMENT_NOT_FOUND', message: 'Target element was not found.' } } : {}),
      });
      steps.push({
        step_id: `step_${id}`, journey_id: `journey_${sim.simulation_id}_${getAgentByType(type).slug.replace(/-/g, '_')}`,
        agent_id: agentIdFor(type), action: t.text, page_url: page, timestamp: ts, status: failed ? 'failed' : 'completed',
      });
    });
  }
  return { actions, steps };
}

export function buildMetrics(sim: SimulationSummary, base: string): PerformanceMetric[] {
  if (sim.simulation_status === 'queued') return [];
  const seed = Number(sim.simulation_id.slice(-3));
  return [0, 1, 2].map((i) => ({
    metric_id: `metric_${sim.simulation_id}_${i}`,
    metric_name: 'page_load_time',
    metric_value: 700 + ((seed * 137 + i * 211) % 1500),
    unit: 'ms',
    timestamp: addSeconds(sim.started_at, (i + 1) * 90),
  })).map((m, i) => ({ ...m, metric_name: `page_load_time (${urlFor(base, i)})` }));
}

export function runStatus(simStatus: SimulationSummary['simulation_status']): AgentRunStatus {
  return simStatus === 'completed' ? 'finished' : simStatus === 'running' ? 'active' : simStatus === 'failed' ? 'stopped' : 'waiting';
}

const SEED_AGENT_BY_OLD_ID: Record<string, AgentType> = { agent_001: EX, agent_002: FR, agent_003: GO, agent_004: AC };

/** Maps the Group 5 issue's old related_agent value to this simulation's agent_id. */
export function normalizeIssue(issue: DetectedIssue): DetectedIssue {
  const type = issue.related_agent ? SEED_AGENT_BY_OLD_ID[issue.related_agent] : undefined;
  return type ? { ...issue, related_agent: agentIdFor(type) } : issue;
}

const GENERIC: Record<AgentType, { type: string; text: string; rec?: string }> = {
  ExplorerAgent: { type: 'observation', text: 'Demo message: I moved through several sections of the application and mapped the main navigation paths.' },
  GoalOrientedAgent: { type: 'goal_result', text: 'Demo message: I followed the configured goals and noted which steps worked and which did not.' },
  FrustratedAgent: { type: 'observation', text: 'Demo message: I repeated a few actions to see where the interface stops responding clearly.' },
  AccessibilityAgent: { type: 'observation', text: 'Demo message: I moved through the page with the keyboard and checked labels and names.' },
};
export const RECOMMENDATIONS: Record<string, string> = {
  repeated_failure: 'Show a clear message when an action fails, and keep the entered data.',
  accessibility: 'Add a visible label or accessible name to the affected element.',
  navigation: 'Add a clearer link or a way back from this page.',
  functional: 'Check that valid input is accepted on this page.',
  usability: 'Make the main action easier to find.',
};

/** Placeholder feedback shown ONLY because no backend exists. Every message is flagged is_demo. */
export function buildDemoFeedback(sim: SimulationSummary, types: AgentType[], issues: DetectedIssue[]): AgentFeedbackMessage[] {
  if (sim.simulation_status === 'queued') return [];
  const out: AgentFeedbackMessage[] = [];
  types.forEach((type, a) => {
    const agentId = agentIdFor(type);
    const g = GENERIC[type];
    out.push({
      feedback_id: `feedback_${sim.simulation_id}_${a}_0`, agent_id: agentId, feedback_type: g.type, feedback_description: g.text,
      timestamp: addSeconds(sim.started_at, 300 + a * 60), is_demo: true,
    });
    if (sim.simulation_status !== 'completed') return;
    issues.filter((i) => i.related_agent === agentId).forEach((issue, j) => {
      out.push({
        feedback_id: `feedback_${sim.simulation_id}_${a}_${j + 1}`, agent_id: agentId, feedback_type: 'issue_report',
        feedback_description: `Demo message: ${issue.description}`,
        timestamp: issue.detected_at, related_issue_ids: [issue.issue_id],
        recommendation: RECOMMENDATIONS[issue.issue_type], is_demo: true,
      });
    });
  });
  return out.sort((x, y) => (x.timestamp ?? '').localeCompare(y.timestamp ?? ''));
}
