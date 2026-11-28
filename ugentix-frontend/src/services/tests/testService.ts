import type { TestSubmissionRequest, TestSubmissionResult } from '../../types/test';

/** Submission contract. No simulation is started from the frontend. */
export interface TestService {
  readonly mode: 'mock' | 'real';
  submitTestConfiguration(request: TestSubmissionRequest): Promise<TestSubmissionResult>;
}
