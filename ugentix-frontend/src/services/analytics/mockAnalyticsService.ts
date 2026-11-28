import { mockSimulationService } from '../simulations/mockSimulationService';
import type { AnalyticsService } from './analyticsService';

export const mockAnalyticsService: AnalyticsService = {
  mode: 'mock',
  async listSimulationRecords() {
    const list = await mockSimulationService.listSimulations();
    return Promise.all(list.map((s) => mockSimulationService.getSimulation(s.simulation_id)));
  },
};
