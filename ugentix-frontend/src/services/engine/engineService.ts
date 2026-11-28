import { api } from '../http';
import { DATA_MODE } from '../../config/data';

/** What the backend's AI Engine will use for the next simulation (never the API key itself). */
export interface EngineInfo {
  engine_mode: string;
  allow_private_targets: boolean;
  llm: {
    mode: 'llm' | 'rule_based';
    provider: string;
    model: string;
    analysis_model: string;
    reason: string;
    max_calls: number;
  };
}

export const engineService = {
  /** Null in mock mode or when the backend cannot be reached: the UI then shows nothing. */
  async getInfo(): Promise<EngineInfo | null> {
    if (DATA_MODE !== 'real') return null;
    try {
      return await api<EngineInfo>('/engine/info', { auth: false });
    } catch {
      return null;
    }
  },
};
