export type AuthMode = 'mock' | 'real';

/**
 * Which authentication service the UI uses.
 * "mock": demo only, nothing is verified or stored.
 * "real": the future backend. It is not available yet.
 */
export const AUTH_MODE: AuthMode = import.meta.env.VITE_AUTH_MODE === 'real' ? 'real' : 'mock';

/** Demo token accepted by the mock reset-password flow. */
export const MOCK_RESET_TOKEN = 'demo';
