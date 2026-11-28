import { DATA_MODE } from '../../config/data';
import { mockIssueService } from './mockIssueService';
import { realIssueService } from './realIssueService';
import type { IssueService } from './issueService';

export const issueService: IssueService = DATA_MODE === 'real' ? realIssueService : mockIssueService;
