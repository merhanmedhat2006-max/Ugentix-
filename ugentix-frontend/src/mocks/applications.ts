import type { Application, DetectedIssue, SimulationSummary } from '../types/application';

/**
 * DEMO DATA ONLY. These are invented examples on reserved example domains.
 * They do not describe real websites or real test results. UGENTIX has no backend yet.
 */
type SeedApplication = Pick<Application, 'application_id' | 'application_name' | 'target_url' | 'description' | 'created_at'>;

export const SEED_APPLICATIONS: SeedApplication[] = [
  { application_id: 'app_001', application_name: 'Demo Store', target_url: 'https://shop.example.com', description: 'Example online store used to show the layout of the application list.', created_at: '2026-09-02T09:00:00Z' },
  { application_id: 'app_002', application_name: 'Demo Booking Portal', target_url: 'https://booking.example.com', description: 'Example appointment booking flow.', created_at: '2026-09-15T12:30:00Z' },
  { application_id: 'app_003', application_name: 'Demo Docs Site', target_url: 'https://docs.example.org', description: 'Example documentation site.', created_at: '2026-10-04T08:15:00Z' },
  { application_id: 'app_004', application_name: 'Demo Admin Dashboard', target_url: 'https://admin.example.com', description: 'Example admin tool that has not been tested yet.', created_at: '2026-11-10T14:00:00Z' },
  { application_id: 'app_005', application_name: 'Demo Landing Page', target_url: 'https://landing.example.net', description: 'Example marketing page.', created_at: '2026-10-21T10:45:00Z' },
];

export const SEED_SIMULATIONS: SimulationSummary[] = [
  { simulation_id: 'sim_001', application_id: 'app_001', test_id: 'test_001', simulation_status: 'completed', started_at: '2026-10-06T10:00:00Z', agent_count: 4, issue_count: 2 },
  { simulation_id: 'sim_002', application_id: 'app_001', test_id: 'test_002', simulation_status: 'completed', started_at: '2026-10-13T11:00:00Z', agent_count: 3, issue_count: 1 },
  { simulation_id: 'sim_003', application_id: 'app_001', test_id: 'test_003', simulation_status: 'failed', started_at: '2026-10-27T09:30:00Z', agent_count: 4, issue_count: 0 },
  { simulation_id: 'sim_004', application_id: 'app_001', test_id: 'test_004', simulation_status: 'completed', started_at: '2026-11-03T13:00:00Z', agent_count: 4, issue_count: 2 },
  { simulation_id: 'sim_005', application_id: 'app_002', test_id: 'test_005', simulation_status: 'completed', started_at: '2026-10-20T15:00:00Z', agent_count: 2, issue_count: 1 },
  { simulation_id: 'sim_006', application_id: 'app_002', test_id: 'test_006', simulation_status: 'completed', started_at: '2026-11-10T09:00:00Z', agent_count: 3, issue_count: 1 },
  { simulation_id: 'sim_007', application_id: 'app_002', test_id: 'test_007', simulation_status: 'running', started_at: '2026-11-17T10:30:00Z', agent_count: 4, issue_count: 0 },
  { simulation_id: 'sim_008', application_id: 'app_003', test_id: 'test_008', simulation_status: 'completed', started_at: '2026-11-03T16:00:00Z', agent_count: 1, issue_count: 1 },
  { simulation_id: 'sim_009', application_id: 'app_003', test_id: 'test_009', simulation_status: 'completed', started_at: '2026-11-17T11:00:00Z', agent_count: 2, issue_count: 0 },
  { simulation_id: 'sim_010', application_id: 'app_005', test_id: 'test_010', simulation_status: 'completed', started_at: '2026-11-10T10:00:00Z', agent_count: 3, issue_count: 1 },
  { simulation_id: 'sim_011', application_id: 'app_005', test_id: 'test_011', simulation_status: 'queued', started_at: '2026-11-24T08:00:00Z', agent_count: 2, issue_count: 0 },
];

export const SEED_ISSUES: DetectedIssue[] = [
  { issue_id: 'issue_001', issue_type: 'repeated_failure', description: 'The same action failed several times in a row.', severity: 'medium', page_url: 'https://shop.example.com/checkout', related_agent: 'agent_002', application_id: 'app_001', simulation_id: 'sim_001', detected_at: '2026-10-06T10:20:00Z' },
  { issue_id: 'issue_002', issue_type: 'accessibility', description: 'A form field has no visible label.', severity: 'high', page_url: 'https://shop.example.com/account', related_agent: 'agent_004', application_id: 'app_001', simulation_id: 'sim_001', detected_at: '2026-10-06T10:24:00Z' },
  { issue_id: 'issue_003', issue_type: 'navigation', description: 'The agent could not locate the contact page.', severity: 'low', page_url: 'https://shop.example.com', related_agent: 'agent_001', application_id: 'app_001', simulation_id: 'sim_002', detected_at: '2026-10-13T11:15:00Z' },
  { issue_id: 'issue_004', issue_type: 'repeated_failure', description: 'The promo code field rejected valid input twice.', severity: 'medium', page_url: 'https://shop.example.com/cart', related_agent: 'agent_002', application_id: 'app_001', simulation_id: 'sim_004', detected_at: '2026-11-03T13:10:00Z' },
  { issue_id: 'issue_005', issue_type: 'accessibility', description: 'Low contrast text on the order summary.', severity: 'low', page_url: 'https://shop.example.com/cart', related_agent: 'agent_004', application_id: 'app_001', simulation_id: 'sim_004', detected_at: '2026-11-03T13:22:00Z' },
  { issue_id: 'issue_006', issue_type: 'functional', description: 'The date picker did not accept a valid date.', severity: 'high', page_url: 'https://booking.example.com/select-date', related_agent: 'agent_002', application_id: 'app_002', simulation_id: 'sim_005', detected_at: '2026-10-20T15:12:00Z' },
  { issue_id: 'issue_007', issue_type: 'navigation', description: 'No clear way back from the confirmation step.', severity: 'medium', page_url: 'https://booking.example.com/confirm', related_agent: 'agent_001', application_id: 'app_002', simulation_id: 'sim_006', detected_at: '2026-11-10T09:18:00Z' },
  { issue_id: 'issue_008', issue_type: 'accessibility', description: 'Images without text alternatives.', severity: 'medium', page_url: 'https://docs.example.org/guide', related_agent: 'agent_004', application_id: 'app_003', simulation_id: 'sim_008', detected_at: '2026-11-03T16:10:00Z' },
  { issue_id: 'issue_009', issue_type: 'usability', description: 'The main call to action is hard to find.', severity: 'low', page_url: 'https://landing.example.net', related_agent: 'agent_001', application_id: 'app_005', simulation_id: 'sim_010', detected_at: '2026-11-10T10:12:00Z' },
];
