import { Button, Card, ErrorState, LoadingState } from '../../components/ui';
import { DemoNotice } from '../../components/applications/DemoNotice';
import { SIMULATION_STATUS_COLOR, SIMULATION_STATUS_LABEL } from '../../components/applications/StatusBadges';
import { ActivityList } from '../../components/dashboard/ActivityList';
import { BarChart, StackedBar } from '../../components/dashboard/Charts';
import { StatCard } from '../../components/dashboard/StatCard';
import { useAsyncData } from '../../hooks/useAsyncData';
import { applicationService, getServiceErrorMessage } from '../../services/applications';
import type { SimulationStatus } from '../../types/application';
import '../../components/applications/applications.css';
import '../../components/dashboard/dashboard.css';

const STATUS_ORDER: SimulationStatus[] = ['completed', 'running', 'queued', 'failed'];

export function DashboardPage() {
  const { data, error, loading, reload } = useAsyncData(() => applicationService.getDashboardSummary(), []);

  return (
    <div className="page">
      <section className="welcome">
        <h1>Welcome to UGENTIX</h1>
        <p>Add a web application, then prepare AI virtual user simulations for it.</p>
      </section>
      <DemoNotice />
      {loading && <LoadingState label="Loading dashboard…" />}
      {error != null && <ErrorState message={getServiceErrorMessage(error)} onRetry={reload} />}
      {data && (
        <>
          <div className="stat-grid">
            <StatCard label="Total Applications" value={data.total_applications} icon="globe" tint="var(--color-sky)" />
            <StatCard label="Total Simulations" value={data.total_simulations} icon="simulation" tint="var(--color-agent-accessibility)" />
            <StatCard label="Completed Tests" value={data.completed_tests} icon="success" tint="var(--color-agent-goal-oriented)" />
            <StatCard label="Detected Issues" value={data.detected_issues} icon="bug" tint="var(--color-agent-explorer)" />
          </div>
          <div className="dash-grid">
            <Card title="Simulations per week (demo data)">
              {data.simulations_per_week.length === 0
                ? <p>No simulations yet.</p>
                : <BarChart points={data.simulations_per_week} title="Simulations per week, demo data" />}
            </Card>
            <Card title="Simulation status overview (demo data)">
              <StackedBar
                title="Simulation status overview, demo data"
                segments={STATUS_ORDER.map((s) => ({ label: SIMULATION_STATUS_LABEL(s), value: data.simulations_by_status[s], color: SIMULATION_STATUS_COLOR[s] }))}
              />
            </Card>
          </div>
          <div className="dash-grid">
            <Card title="Recent activity (demo data)"><ActivityList items={data.recent_activity} /></Card>
            <Card title="Quick actions">
              <div className="quick-actions" style={{ gridTemplateColumns: '1fr' }}>
                <Button to="/applications/new" icon="newTest" fullWidth>Add Application</Button>
                <Button to="/applications" variant="secondary" icon="globe" fullWidth>View Applications</Button>
                <Button to="/tests/new" variant="secondary" icon="simulation" fullWidth>Start New Test</Button>
                <Button to="/reports" variant="secondary" icon="report" fullWidth>View Reports</Button>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
