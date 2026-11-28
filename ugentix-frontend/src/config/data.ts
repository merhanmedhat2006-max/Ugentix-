/** Data mode for application data. "mock" is the default and the only working mode. */
export type DataMode = 'mock' | 'real';
export const DATA_MODE: DataMode = import.meta.env.VITE_DATA_MODE === 'real' ? 'real' : 'mock';
