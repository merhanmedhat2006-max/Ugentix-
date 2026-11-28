import { DATA_MODE } from '../../config/data';
import { mockTestService } from './mockTestService';
import { realTestService } from './realTestService';
import type { TestService } from './testService';

export const testService: TestService = DATA_MODE === 'real' ? realTestService : mockTestService;
