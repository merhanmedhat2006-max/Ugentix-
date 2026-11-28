import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, Card, EmptyState, ErrorState, Input, LoadingState, Select } from '../../components/ui';
import { AgentStack } from '../../components/simulations/parts';
import { DemoNotice } from '../../components/applications/DemoNotice';
import { SimulationStatusBadge } from '../../components/applications/StatusBadges';
import { AGENT_DETAILS } from '../../config/agentDetails';
import { useAsyncData } from '../../hooks/useAsyncData';
import { formatDateTime } from '../../lib/format';
import { errorText, simulationService } from '../../services/simulations';
import '../../components/applications/applications.css';
import '../../components/simulations/simulations.css';

const STATUS = [
  { value: 'queued', label: 'Queued' }, { value: 'running', label: 'Running' },
  { value: 'completed', label: 'Completed' }, { value: 'failed', label: 'Failed' },
];

export function SimulationsPage() {
  const { data, error, loading, reload } = useAsyncData(() => simulationService.listSimulations(), []);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('');
  const [agent, setAgent] = useState('');

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (data ?? []).filter((s) =>
      (!status || s.simulation_status === status) &&
      (!agent || s.selected_agents.includes(agent as never)) &&
      (!q || s.simulation_id.toLowerCase().includes(q) || s.application_name.toLowerCase().includes(q) || s.test_id.toLowerCase().includes(q)));
  }, [data, query, status, agent]);
  const filtering = query.trim() !== '' || status !== '' || agent !== '';
  const clear = () => { setQuery(''); setStatus(''); setAgent(''); };

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Simulations</h1><p>Every simulation run for your applications.</p></div>
        <div className="page-head__actions"><Button to="/tests/new" icon="newTest">Start New Test</Button></div>
      </div>
      <DemoNotice />
      {loading && <LoadingState label="Loading simulations…" />}
      {error != null && <ErrorState message={errorText(error)} onRetry={reload} />}
      {data && data.length === 0 && <EmptyState title="No simulations yet" description="Configure a test to create one." action={<Button to="/tests/new">Start New Test</Button>} />}
      {data && data.length > 0 && (
        <>
          <div className="filters" role="search" style={{ gridTemplateColumns: undefined }}>
            <Input label="Search" type="search" name="search" placeholder="Simulation ID, test ID or application" value={query} onChange={(e) => setQuery(e.target.value)} />
            <Select label="Status" name="status" placeholder="All statuses" options={STATUS} value={status} onChange={(e) => setStatus(e.target.value)} />
            <Select label="Agent" name="agent" placeholder="All agents" options={AGENT_DETAILS.map((a) => ({ value: a.agent_type, label: a.name }))} value={agent} onChange={(e) => setAgent(e.target.value)} />
            <Button variant="secondary" onClick={clear} disabled={!filtering}>Clear filters</Button>
          </div>
          <p className="filters__count" role="status">Showing {visible.length} of {data.length} simulations</p>
          {visible.length === 0 ? (
            <EmptyState title="No simulations match" description="Try a different search or clear the filters." action={<Button variant="secondary" onClick={clear}>Clear filters</Button>} />
          ) : (
            <Card padding="none">
              <div className="table-wrap">
                <table className="data-table sim-table" style={{ minWidth: 820 }}>
                  <caption className="sr-only">Simulations (demo data)</caption>
                  <thead><tr><th scope="col">Simulation ID</th><th scope="col">Application</th><th scope="col">Start time</th><th scope="col">Status</th><th scope="col">Selected agents</th><th scope="col">Actions</th></tr></thead>
                  <tbody>
                    {visible.map((s) => (
                      <tr key={s.simulation_id}>
                        <th scope="row">{s.simulation_id}</th>
                        <td><Link className="link" to={`/applications/${s.application_id}`}>{s.application_name}</Link></td>
                        <td>{formatDateTime(s.started_at)}</td>
                        <td><SimulationStatusBadge status={s.simulation_status} /></td>
                        <td><AgentStack types={s.selected_agents} /></td>
                        <td>
                          <div className="row-actions">
                            <Button to={`/simulations/${s.simulation_id}`} size="sm" variant="secondary">View details</Button>
                            {s.simulation_status === 'running' && <Button to={`/simulations/${s.simulation_id}/live`} size="sm">Live monitor</Button>}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
