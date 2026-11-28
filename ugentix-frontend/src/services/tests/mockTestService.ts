import type { TestService } from './testService';

let counter = 0;

/** Demo only. Sends nothing anywhere, stores nothing, and never starts a simulation. */
export const mockTestService: TestService = {
  mode: 'mock',
  async submitTestConfiguration() {
    await new Promise((r) => setTimeout(r, 600));
    counter += 1;
    return {
      submission_status: 'mock_not_sent',
      test_id: `test_demo_${String(counter).padStart(3, '0')}`,
      simulation_started: false,
      message: 'Demo mode: the configuration was checked in your browser only. It was not sent anywhere and no simulation was started.',
    };
  },
};
