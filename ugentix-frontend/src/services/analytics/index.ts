import { DATA_MODE } from '../../config/data';
import { mockAnalyticsService } from './mockAnalyticsService';
import { realAnalyticsService } from './realAnalyticsService';
import type { AnalyticsService } from './analyticsService';

export const analyticsService: AnalyticsService = DATA_MODE === 'real' ? realAnalyticsService : mockAnalyticsService;
