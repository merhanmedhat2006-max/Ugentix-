import { DATA_MODE } from '../../config/data';
import { Link, useParams } from 'react-router-dom';
import { AgentIdentity } from '../../components/agents/AgentIdentity';
import { NoSettingsNote, SettingsFields } from '../../components/agents/SettingsFields';
import { BackLink } from '../../components/applications/DetailLists';
import { Badge, Button, Card, ErrorState } from '../../components/ui';
import { AGENT_DETAILS, getAgentBySlug } from '../../config/agentDetails';
import { AGENT_SETTING_DEFINITIONS } from '../../config/testConfig';
import '../../components/applications/applications.css';

export function AgentDetailsPage() {
  const { id } = useParams();
  const agent = getAgentBySlug(id);
  if (!agent) {
    return (
      <div className="page">
        <BackLink to="/agents">Back to agents</BackLink>
        <ErrorState title="Agent not found" message="There is no agent with this address." />
        <Button to="/agents">View all agents</Button>
      </div>
    );
  }
  const definitions = AGENT_SETTING_DEFINITIONS[agent.agent_type];
  return (
    <div className="page">
      <BackLink to="/agents">Back to agents</BackLink>
      <section className="agent-hero">
        <div className="agent-hero__media" style={{ background: agent.color }}>
          <img src={agent.image} alt={`${agent.name} character`} />
        </div>
        <div className="agent-hero__text">
          <div><Badge tone={DATA_MODE === 'real' ? 'success' : 'neutral'}>{DATA_MODE === 'real' ? 'Available' : 'Planned, not implemented yet'}</Badge></div>
          <h1>{agent.name}</h1>
          <p className="agent-hero__role">{agent.role}</p>
          <p>{agent.description}</p>
          <div><Button to={`/tests/new?agents=${agent.slug}`} icon="simulation">Use in a new test</Button></div>
        </div>
      </section>
      <div className="dash-grid" style={{ display: 'grid', gap: 'var(--space-4)' }}>
        <Card title="Planned responsibilities">
          <ul className="plain-list">{agent.responsibilities.map((r) => <li key={r}>{r}</li>)}</ul>
        </Card>
        <Card title="Supported interaction areas (planned)">
          <ul className="plain-list">{agent.interaction_areas.map((r) => <li key={r}>{r}</li>)}</ul>
        </Card>
      </div>
      <Card title="Agent settings">
        <p style={{ marginTop: 0 }}>Settings are chosen per test. You can turn this agent on or off in the test wizard.</p>
        {definitions.length > 0
          ? <SettingsFields definitions={definitions} values={{}} onChange={() => undefined} idPrefix={`detail-${agent.slug}`} />
          : <NoSettingsNote what="agent" />}
      </Card>
      <Card title="Other agents">
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-4)' }}>
          {AGENT_DETAILS.filter((a) => a.slug !== agent.slug).map((a) => (
            <Link key={a.slug} to={`/agents/${a.slug}`}><AgentIdentity image={a.image} name={a.name} role={a.role} color={a.color} size="sm" /></Link>
          ))}
        </div>
      </Card>
    </div>
  );
}
