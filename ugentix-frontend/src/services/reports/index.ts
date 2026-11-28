import { DATA_MODE } from '../../config/data';
import { mockReportService } from './mockReportService';
import { realReportService } from './realReportService';
import type { ReportService } from './reportService';

export const reportService: ReportService = DATA_MODE === 'real' ? realReportService : mockReportService;
