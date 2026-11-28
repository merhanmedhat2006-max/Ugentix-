import { DATA_MODE } from '../../config/data';
import { Alert } from '../ui';

/** Shown on every page that displays mock data. */
export function DemoNotice() {
  if (DATA_MODE === 'real') return null; // real backend: these are real results
  return (
    <Alert tone="info">
      <strong>Demo data.</strong> The numbers, applications and charts on this page are examples. They are not real results, and changes reset when you reload.
    </Alert>
  );
}
