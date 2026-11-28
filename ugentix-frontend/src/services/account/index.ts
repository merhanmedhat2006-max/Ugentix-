import { DATA_MODE } from '../../config/data';
import { mockAccountService } from './mockAccountService';
import { realAccountService } from './realAccountService';
import type { AccountService } from './accountService';

export const accountService: AccountService = DATA_MODE === 'real' ? realAccountService : mockAccountService;
