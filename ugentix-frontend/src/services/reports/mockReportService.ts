import { RECOMMENDATIONS } from '../../mocks/simulations';
import { ServiceError } from '../../types/application';
import type { ReportDetails } from '../../types/report';
import { mockSimulationService } from '../simulations/mockSimulationService';
import type { ReportService } from './reportService';

/** Demo reports: one per finished (completed or failed) demo simulation. Queued and running ones have none yet. */
async function buildAll(): Promise<ReportDetails[]> {
  const sims = await mockSimulationService.listSimulations();
  const finished = sims.filter((s) => s.simulation_status === 'completed' || s.simulation_status === 'failed');
  const details = await Promise.all(finished.map((s) => mockSimulationService.getSimulation(s.simulation_id)));
  return details
    .map((d): ReportDetails => ({
      report_id: `report_${d.simulation_id.replace('sim_', '')}`,
      test_id: d.test_id,
      simulation_status: d.simulation_status,
      detected_issues: d.issues,
      performance_metrics: d.performance_metrics,
      agent_feedback: d.agent_feedback.map(({ feedback_id, agent_id, feedback_type, feedback_description }) => ({ feedback_id, agent_id, feedback_type, feedback_description })),
      generated_at: d.ended_at ?? d.started_at,
      simulation_id: d.simulation_id,
      application_id: d.application_id,
      application_name: d.application_name,
      test_configuration: d.test_configuration,
      agent_run_status: d.agent_run_status,
      actions: d.actions,
      journey_steps: d.journey_steps,
      feedback_messages: d.agent_feedback,
      recommendations: d.issues.flatMap((i) => (RECOMMENDATIONS[i.issue_type] ? [{ issue_id: i.issue_id, text: RECOMMENDATIONS[i.issue_type] }] : [])),
    }))
    .sort((a, b) => b.generated_at.localeCompare(a.generated_at));
}

export const mockReportService: ReportService = {
  mode: 'mock',
  listReports: buildAll,
  async getReport(id) {
    const found = (await buildAll()).find((r) => r.report_id === id);
    if (!found) throw new ServiceError('not_found', 'This report does not exist.');
    return found;
  },
};
