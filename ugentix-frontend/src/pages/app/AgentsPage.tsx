import { DATA_MODE } from '../../config/data';
import { useState } from 'react';
import { AgentCard } from '../../components/agents/AgentCard';
import { Alert, Button } from '../../components/ui';
import { AGENT_DETAILS } from '../../config/agentDetails';
import '../../components/applications/applications.css';

export function AgentsPage() {
  const [selected, setSelected] = useState<string[]>([]);
  const toggle = (slug: string) => setSelected((s) => (s.includes(slug) ? s.filter((x) => x !== slug) : [...s, slug]));

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>AI Agents</h1>
          <p>The four agents that simulate different kinds of users.</p>
        </div>
      </div>
      {DATA_MODE === 'mock' && <Alert tone="info">The agents are planned and have not been implemented yet. This page shows their planned identity and role only.</Alert>}
      <div className="agent-list-grid">
        {AGENT_DETAILS.map((a) => <AgentCard key={a.slug} agent={a} selected={selected.includes(a.slug)} onToggle={toggle} />)}
      </div>
      {selected.length > 0 && (
        <div className="selection-bar" role="region" aria-label="Selected agents">
          <p>{selected.length} agent{selected.length > 1 ? 's' : ''} selected</p>
          <div className="selection-bar__actions">
            <Button variant="secondary" onClick={() => setSelected([])}>Clear</Button>
            <Button to={`/tests/new?agents=${selected.join(',')}`} icon="simulation">Configure a test with these agents</Button>
          </div>
        </div>
      )}
    </div>
  );
}
