import { SEED_APPLICATIONS, SEED_ISSUES, SEED_SIMULATIONS } from '../../mocks/applications';
import {
  ServiceError,
  type ActivityItem, type Application, type ApplicationDraft, type ApplicationStats, type ApplicationStatus,
  type DashboardSummary, type DetectedIssue, type IssueSeverity, type SimulationStatus, type SimulationSummary,
} from '../../types/application';
import type { ApplicationService } from './applicationService';

/**
 * In-memory demo service. Changes live only in this tab and reset on reload.
 * Nothing is written to localStorage, sessionStorage or cookies, and no network request is made.
 */
let apps = SEED_APPLICATIONS.map((a) => ({ ...a }));
let sims = SEED_SIMULATIONS.map((s) => ({ ...s }));
let issues = SEED_ISSUES.map((i) => ({ ...i }));
let counter = 100;

const delay = (ms = 250) => new Promise<void>((resolve) => setTimeout(resolve, ms));
const emptySeverity = (): Record<IssueSeverity, number> => ({ low: 0, medium: 0, high: 0 });

function derive(a: (typeof apps)[number]): Application {
  const own = sims.filter((s) => s.application_id === a.application_id);
  const tested = own.filter((s) => s.simulation_status === 'completed' || s.simulation_status === 'failed');
  const last = tested.map((s) => s.started_at).sort().pop() ?? null;
  const status: ApplicationStatus = own.some((s) => s.simulation_status === 'running' || s.simulation_status === 'queued')
    ? 'testing' : own.length > 0 ? 'tested' : 'not_tested';
  return { ...a, last_tested_at: last, simulation_count: own.length, status };
}

function find(id: string) {
  const found = apps.find((a) => a.application_id === id);
  if (!found) throw new ServiceError('not_found', 'This application does not exist or was deleted.');
  return found;
}

function weekStart(iso: string): number {
  const d = new Date(iso);
  const day = (d.getUTCDay() + 6) % 7; // Monday = 0
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - day);
}

function buildActivity(): ActivityItem[] {
  const items: ActivityItem[] = [];
  for (const a of apps) items.push({ activity_id: `act_app_${a.application_id}`, application_id: a.application_id, message: `Added application "${a.application_name}"`, timestamp: a.created_at });
  for (const s of sims) {
    const name = apps.find((a) => a.application_id === s.application_id)?.application_name ?? 'application';
    const verb: Record<SimulationStatus, string> = { queued: 'Queued a simulation for', running: 'Started a simulation for', completed: 'Completed a simulation for', failed: 'A simulation failed for' };
    items.push({ activity_id: `act_${s.simulation_id}`, application_id: s.application_id, message: `${verb[s.simulation_status]} "${name}"`, timestamp: s.started_at });
  }
  return items.sort((x, y) => y.timestamp.localeCompare(x.timestamp)).slice(0, 6);
}

export const mockApplicationService: ApplicationService = {
  mode: 'mock',

  async getDashboardSummary(): Promise<DashboardSummary> {
    await delay();
    const by: Record<SimulationStatus, number> = { queued: 0, running: 0, completed: 0, failed: 0 };
    sims.forEach((s) => { by[s.simulation_status] += 1; });
    const sev = emptySeverity();
    issues.forEach((i) => { sev[i.severity] += 1; });
    const latest = sims.length ? Math.max(...sims.map((s) => weekStart(s.started_at))) : 0;
    const week = 7 * 24 * 3600 * 1000;
    const points = sims.length
      ? Array.from({ length: 6 }, (_, k) => {
          const start = latest - (5 - k) * week;
          const label = new Date(start).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
          return { label, value: sims.filter((s) => weekStart(s.started_at) === start).length };
        })
      : [];
    return {
      total_applications: apps.length,
      total_simulations: sims.length,
      completed_tests: by.completed,
      detected_issues: issues.length,
      simulations_by_status: by,
      simulations_per_week: points,
      issues_by_severity: sev,
      recent_activity: buildActivity(),
    };
  },

  async listApplications() { await delay(); return apps.map(derive); },

  async getApplication(id) { await delay(); return derive(find(id)); },

  async createApplication(draft: ApplicationDraft) {
    await delay(400);
    counter += 1;
    const created = {
      application_id: `app_${counter}`,
      application_name: draft.application_name.trim(),
      target_url: draft.target_url.trim(),
      description: draft.description.trim(),
      created_at: new Date().toISOString(),
    };
    apps = [created, ...apps];
    return derive(created);
  },

  async updateApplication(id, draft) {
    await delay(400);
    const current = find(id);
    const next = { ...current, application_name: draft.application_name.trim(), target_url: draft.target_url.trim(), description: draft.description.trim() };
    apps = apps.map((a) => (a.application_id === id ? next : a));
    return derive(next);
  },

  async deleteApplication(id) {
    await delay(400);
    find(id);
    apps = apps.filter((a) => a.application_id !== id);
    sims = sims.filter((s) => s.application_id !== id);
    issues = issues.filter((i) => i.application_id !== id);
  },

  async listSimulations(id): Promise<SimulationSummary[]> {
    await delay();
    find(id);
    return sims.filter((s) => s.application_id === id).sort((a, b) => b.started_at.localeCompare(a.started_at));
  },

  async listIssues(id): Promise<DetectedIssue[]> {
    await delay();
    find(id);
    return issues.filter((i) => i.application_id === id).sort((a, b) => b.detected_at.localeCompare(a.detected_at));
  },

  async getApplicationStats(id): Promise<ApplicationStats> {
    await delay();
    const app = derive(find(id));
    const own = sims.filter((s) => s.application_id === id);
    const sev = emptySeverity();
    const ownIssues = issues.filter((i) => i.application_id === id);
    ownIssues.forEach((i) => { sev[i.severity] += 1; });
    return {
      total_simulations: own.length,
      completed_simulations: own.filter((s) => s.simulation_status === 'completed').length,
      failed_simulations: own.filter((s) => s.simulation_status === 'failed').length,
      total_issues: ownIssues.length,
      issues_by_severity: sev,
      last_tested_at: app.last_tested_at,
    };
  },
};
