import { SEED_SIMULATIONS } from '../../mocks/applications';
import {
  SIM_AGENTS, SIM_GOALS, buildDemoFeedback, buildMetrics, buildTimeline, normalizeIssue, runStatus,
} from '../../mocks/simulations';
import { agentIdFor } from '../../config/agentDetails';
import { ServiceError, type SimulationSummary } from '../../types/application';
import type { LiveSnapshot, SimulationDetails, SimulationListItem } from '../../types/simulation';
import { mockApplicationService } from '../applications/mockApplicationService';
import type { LiveListener, SimulationLiveService, SimulationService } from './simulationService';

const delay = (ms = 250) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/** Application names come from the Group 5 mock, so a deleted demo application drops its simulations here too. */
async function load(simulationId: string) {
  const sim = SEED_SIMULATIONS.find((s) => s.simulation_id === simulationId);
  const apps = await mockApplicationService.listApplications();
  const app = sim && apps.find((a) => a.application_id === sim.application_id);
  if (!sim || !app) throw new ServiceError('not_found', 'This simulation does not exist.');
  return { sim, app };
}

const toItem = (sim: SimulationSummary, app: { application_name: string; target_url: string }): SimulationListItem => ({
  simulation_id: sim.simulation_id, test_id: sim.test_id, application_id: sim.application_id,
  application_name: app.application_name, target_url: app.target_url, simulation_status: sim.simulation_status,
  started_at: sim.started_at, selected_agents: SIM_AGENTS[sim.simulation_id] ?? [], issue_count: sim.issue_count,
});

export const mockSimulationService: SimulationService = {
  mode: 'mock',

  async listSimulations() {
    await delay();
    const apps = await mockApplicationService.listApplications();
    return SEED_SIMULATIONS
      .map((s) => ({ s, app: apps.find((a) => a.application_id === s.application_id) }))
      .filter((x): x is { s: SimulationSummary; app: NonNullable<typeof x.app> } => Boolean(x.app))
      .map(({ s, app }) => toItem(s, app))
      .sort((a, b) => b.started_at.localeCompare(a.started_at));
  },

  async getSimulation(id): Promise<SimulationDetails> {
    await delay();
    const { sim, app } = await load(id);
    const types = SIM_AGENTS[id] ?? [];
    const { actions, steps } = buildTimeline(sim, app.target_url, types);
    const issues = (await mockApplicationService.listIssues(app.application_id))
      .filter((i) => i.simulation_id === id).map(normalizeIssue);
    const status = runStatus(sim.simulation_status);
    return {
      ...toItem(sim, app),
      ended_at: sim.simulation_status === 'completed' || sim.simulation_status === 'failed'
        ? new Date(new Date(sim.started_at).getTime() + 15 * 60 * 1000).toISOString() : null,
      test_configuration: {
        test_id: sim.test_id,
        target_url: app.target_url,
        selected_agents: types.map((t) => ({ agent_id: agentIdFor(t), agent_type: t, agent_settings: {}, enabled: true })),
        testing_goals: SIM_GOALS.default,
        simulation_settings: {},
      },
      agent_run_status: Object.fromEntries(types.map((t) => [agentIdFor(t), status])),
      actions,
      journey_steps: steps,
      issues,
      performance_metrics: buildMetrics(sim, app.target_url),
      agent_feedback: buildDemoFeedback(sim, types, issues),
    };
  },
};

/**
 * Demo live service. It does NOT stream anything: it delivers one static snapshot built from the demo data,
 * and the UI says so. Stopping is not supported.
 */
export const mockSimulationLiveService: SimulationLiveService = {
  mode: 'mock',
  capabilities: { live_updates: false, stop_simulation: false },

  subscribe(id: string, listener: LiveListener) {
    let active = true;
    mockSimulationService.getSimulation(id).then(
      (d) => {
        if (!active) return;
        const agents = d.test_configuration.selected_agents.map((a) => {
          const own = d.journey_steps.filter((s) => s.agent_id === a.agent_id);
          const last = own[own.length - 1];
          return {
            agent_id: a.agent_id, agent_type: a.agent_type, status: d.agent_run_status[a.agent_id],
            current_action: last?.action ?? null, current_page_url: last?.page_url ?? null, step_count: own.length,
          };
        });
        const snapshot: LiveSnapshot = {
          simulation_id: d.simulation_id, simulation_status: d.simulation_status, agents,
          journey: d.journey_steps, step_count: d.journey_steps.length, issue_count: d.issues.length,
          updated_at: d.started_at,
        };
        listener({ snapshot });
      },
      (e) => { if (active) listener({ error: e instanceof ServiceError ? e.message : 'Could not load this simulation.' }); },
    );
    return () => { active = false; };
  },

  async stopSimulation() {
    throw new ServiceError('not_available', 'Stopping a simulation is not supported yet.');
  },
};
