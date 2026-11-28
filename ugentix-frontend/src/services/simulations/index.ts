import { DATA_MODE } from '../../config/data';
import { ServiceError } from '../../types/application';
import { mockSimulationLiveService, mockSimulationService } from './mockSimulationService';
import { realSimulationLiveService, realSimulationService } from './realSimulationService';
import type { SimulationLiveService, SimulationService } from './simulationService';

export const simulationService: SimulationService = DATA_MODE === 'real' ? realSimulationService : mockSimulationService;
export const simulationLiveService: SimulationLiveService = DATA_MODE === 'real' ? realSimulationLiveService : mockSimulationLiveService;
export type { SimulationService, SimulationLiveService };

export const errorText = (e: unknown) => (e instanceof ServiceError ? e.message : 'Something went wrong. Please try again.');
