import { RECOMMENDATIONS } from '../../mocks/simulations';
import { ServiceError } from '../../types/application';
import type { IssueDetails, IssueListItem } from '../../types/report';
import { mockSimulationService } from '../simulations/mockSimulationService';
import type { IssueService } from './issueService';

/** Demo issues come from the demo simulations, so every list agrees with Groups 5 and 7. */
async function loadAll() {
  const sims = await mockSimulationService.listSimulations();
  return Promise.all(sims.map((s) => mockSimulationService.getSimulation(s.simulation_id)));
}

export const mockIssueService: IssueService = {
  mode: 'mock',

  async listIssues() {
    const all = await loadAll();
    const rows: IssueListItem[] = all.flatMap((d) => d.issues.map((i) => ({ ...i, application_name: d.application_name })));
    return rows.sort((a, b) => b.detected_at.localeCompare(a.detected_at));
  },

  async getIssue(id): Promise<IssueDetails> {
    const all = await loadAll();
    for (const d of all) {
      const issue = d.issues.find((i) => i.issue_id === id);
      if (issue) {
        return {
          issue,
          application_name: d.application_name,
          target_url: d.target_url,
          simulation: d,
          evidence: [],
          related_steps: d.journey_steps.filter((s) => s.agent_id === issue.related_agent),
          recommendation: RECOMMENDATIONS[issue.issue_type] ?? null,
        };
      }
    }
    throw new ServiceError('not_found', 'This issue does not exist.');
  },
};
