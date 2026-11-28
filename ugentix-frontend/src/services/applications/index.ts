import { DATA_MODE } from '../../config/data';
import { ServiceError } from '../../types/application';
import { mockApplicationService } from './mockApplicationService';
import { realApplicationService } from './realApplicationService';
import type { ApplicationService } from './applicationService';

export const applicationService: ApplicationService = DATA_MODE === 'real' ? realApplicationService : mockApplicationService;
export type { ApplicationService };

export function getServiceErrorMessage(error: unknown): string {
  if (error instanceof ServiceError) return error.message;
  return 'Something went wrong. Please try again.';
}
