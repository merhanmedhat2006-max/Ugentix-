import { Link, useParams } from 'react-router-dom';
import { AgentIdentity } from '../../components/agents/AgentIdentity';
import { BackLink } from '../../components/applications/DetailLists';
import { DemoNotice } from '../../components/applications/DemoNotice';
import { SeverityBadge, SimulationStatusBadge } from '../../components/applications/StatusBadges';
import { AgentFeedbackChat } from '../../components/feedback/AgentFeedbackChat';
import { RelatedAgent } from '../../components/issues/AgentChip';
import { MetricsTable } from '../../components/simulations/parts';
import { Alert, Badge, Button, Card, EmptyState, ErrorState, LoadingState } from '../../components/ui';
import { getAgentByType } from '../../config/agentDetails';
import { useAsyncData } from '../../hooks/useAsyncData';
import { formatDateTime } from '../../lib/format';
import { DATA_MODE } from '../../config/data';
import { reportService } from '../../services/reports';
import { errorText } from '../../services/simulations';
import '../../components/applications/applications.css';
import '../../components/simulations/simulations.css';
import '../../components/charts/charts.css';

export function ReportDetailsPage() {
  const { id = '' } = useParams();
  const { data: r, error, loading, reload } = useAsyncData(() => reportService.getReport(id), [id]);

  if (loading && !r) return <div className="page"><LoadingState label="Loading report…" /></div>;
  if (error != null || !r) {
    return (
      <div className="page">
        <BackLink to="/reports">Back to reports</BackLink>
        <ErrorState title="Report not found" message={errorText(error)} onRetry={reload} />
      </div>
    );
  }
  const cfg = r.test_configuration;
  const okActions = r.actions.filter((a) => a.action_result === 'success').length;
  const failedActions = r.actions.length - okActions;
  const high = r.detected_issues.filter((i) => i.severity === 'high').length;

  return (
    <div className="page">
      <div className="no-print"><BackLink to="/reports">Back to reports</BackLink></div>
      <div className="page-head">
        <div><h1>Report {r.report_id}</h1><SimulationStatusBadge status={r.simulation_status} /></div>
        <div className="page-head__actions no-print">
          <Button icon="report" onClick={() => window.print()}>Print report</Button>
          <Button to={`/simulations/${r.simulation_id}`} variant="secondary">View simulation</Button>
        </div>
      </div>
      <div className="no-print"><DemoNotice /></div>
      <p className="settings-note no-print" style={{ margin: 0 }}>
        To save a PDF, choose “Save as PDF” in the print window. There is no separate PDF export.
      </p>

      <Card title="Report overview">
        <dl className="sim-facts">
          <div className="sim-fact"><dt>Report ID</dt><dd>{r.report_id}</dd></div>
          <div className="sim-fact"><dt>Test ID</dt><dd>{r.test_id}</dd></div>
          <div className="sim-fact"><dt>Simulation status</dt><dd><SimulationStatusBadge status={r.simulation_status} /></dd></div>
          <div className="sim-fact"><dt>Generated</dt><dd>{formatDateTime(r.generated_at)}</dd></div>
          <div className="sim-fact"><dt>Application</dt><dd><Link className="link" to={`/applications/${r.application_id}`}>{r.application_name}</Link></dd></div>
          <div className="sim-fact"><dt>Simulation</dt><dd><Link className="link" to={`/simulations/${r.simulation_id}`}>{r.simulation_id}</Link></dd></div>
          <div className="sim-fact"><dt>Target URL</dt><dd style={{ overflowWrap: 'anywhere' }}>{cfg.target_url}</dd></div>
          <div className="sim-fact"><dt>Issues</dt><dd>{r.detected_issues.length}</dd></div>
          <div className="sim-fact"><dt>AI mode</dt><dd>{r.summary?.llm ? (r.summary.llm.mode === 'llm' ? `${r.summary.llm.provider} / ${r.summary.llm.model} (${r.summary.llm.calls} model calls)` : 'Rule-based') : '—'}</dd></div>
        </dl>
      </Card>

      <Card title="Executive summary">
        {r.summary?.executive_summary && <p style={{ marginTop: 0, fontWeight: 500 }}>{r.summary.executive_summary}</p>}
        {r.summary?.site_overview && <p className="settings-note" style={{ marginTop: 0 }}>{r.summary.site_overview}</p>}
        <p style={{ marginTop: 0 }}>
          {`Simulation ${r.simulation_id} on ${r.application_name} ${r.simulation_status === 'failed' ? 'failed' : 'completed'}. ${cfg.selected_agents.length} agent${cfg.selected_agents.length === 1 ? '' : 's'} took ${r.journey_steps.length} recorded step${r.journey_steps.length === 1 ? '' : 's'}. ${r.detected_issues.length === 0 ? 'No issues were detected.' : `${r.detected_issues.length} issue${r.detected_issues.length === 1 ? ' was' : 's were'} detected${high ? `, ${high} of high severity` : ''}.`}`}
        </p>
        {r.summary ? (
          <>
            <dl className="sim-facts">
              <div className="sim-fact"><dt>Health score</dt><dd>{r.summary.health_score} / 100</dd></div>
              <div className="sim-fact"><dt>High severity</dt><dd>{r.summary.issues_by_severity.high}</dd></div>
              <div className="sim-fact"><dt>Medium severity</dt><dd>{r.summary.issues_by_severity.medium}</dd></div>
              <div className="sim-fact"><dt>Low severity</dt><dd>{r.summary.issues_by_severity.low}</dd></div>
              <div className="sim-fact"><dt>Pages visited</dt><dd>{r.summary.pages_visited}</dd></div>
            </dl>
            {r.summary.notes.map((n) => <Alert key={n} tone="info">{n}</Alert>)}
          </>
        ) : (
          <Alert tone="info">This summary is built from the counts in this report. No written summary from the agents is available.</Alert>
        )}
      </Card>

      <Card title="Simulation results">
        <dl className="sim-facts">
          <div className="sim-fact"><dt>Journey steps</dt><dd>{r.journey_steps.length}</dd></div>
          <div className="sim-fact"><dt>Recorded actions</dt><dd>{r.actions.length}</dd></div>
          <div className="sim-fact"><dt>Successful actions</dt><dd>{okActions}</dd></div>
          <div className="sim-fact"><dt>Failed actions</dt><dd>{failedActions}</dd></div>
        </dl>
      </Card>

      <div className="details-grid">
        <div className="details-col">
          <Card title="Selected agents">
            {cfg.selected_agents.length === 0 ? <p>No agents were selected.</p> : (
              <ul className="review-agents">
                {cfg.selected_agents.map((a) => {
                  const p = getAgentByType(a.agent_type);
                  return (
                    <li key={a.agent_id} style={{ background: p.color }}>
                      <AgentIdentity image={p.image} name={p.name} role={p.role} color="var(--color-white)" size="sm" />
                      {a.enabled ? <Badge tone="success">Enabled</Badge> : <Badge>Disabled</Badge>}
                    </li>
                  );
                })}
              </ul>
            )}
          </Card>
        </div>
        <div className="details-col">
          <Card title="Testing goals">
            {cfg.testing_goals.length === 0 ? <p>No testing goals were set.</p> : <ol className="plain-list">{cfg.testing_goals.map((g) => <li key={g}>{g}</li>)}</ol>}
          </Card>
        </div>
      </div>

      {r.summary?.top_priorities && r.summary.top_priorities.length > 0 && (
        <Card title="What to fix first (written by the AI report writer)">
          <ol className="plain-list" style={{ margin: 0, display: 'grid', gap: 'var(--space-3)' }}>
            {r.summary.top_priorities.map((p) => (
              <li key={p.issue_id}>
                <strong>{p.title || p.issue_id}</strong>{' '}
                <Link className="link" to={`/issues/${p.issue_id}`}>{p.issue_id}</Link>
                <div style={{ marginTop: 4 }}>{p.why}</div>
                {p.fix && <div className="settings-note" style={{ margin: '4px 0 0' }}>Fix: {p.fix}</div>}
              </li>
            ))}
          </ol>
        </Card>
      )}

      <Card title={`Detected issues (${r.detected_issues.length})`}>
        {r.detected_issues.length === 0 ? <EmptyState title="No issues detected" description="This simulation did not report any issues." /> : (
          <ul className="issue-list">
            {r.detected_issues.map((i) => (
              <li key={i.issue_id} className="issue-list__item">
                <div className="issue-list__head"><SeverityBadge severity={i.severity} /><Link to={`/issues/${i.issue_id}`} style={{ fontWeight: 600, textDecoration: 'underline' }}>{i.issue_id}</Link></div>
                <p className="issue-list__desc">{i.description}</p>
                <p style={{ margin: '0 0 8px', overflowWrap: 'anywhere' }}>{i.page_url}</p>
                <RelatedAgent agentId={i.related_agent} />
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title="Performance metrics"><MetricsTable metrics={r.performance_metrics} /></Card>

      <Card title="Agent feedback">
        <AgentFeedbackChat messages={r.feedback_messages} agentIds={cfg.selected_agents.map((a) => a.agent_id)} statusByAgent={r.agent_run_status} issues={r.detected_issues} />
      </Card>

      <Card title="Recommendations">
        {r.recommendations.length === 0 ? <p style={{ margin: 0 }}>No recommendations are available for this report.</p> : (
          <>
            {DATA_MODE === 'mock' && <Alert tone="warning"><strong>Demo recommendations.</strong> Example text, not produced by an agent.</Alert>}
            <ul className="plain-list" style={{ marginTop: 'var(--space-3)' }}>
              {r.recommendations.map((x) => <li key={x.issue_id}><Link to={`/issues/${x.issue_id}`} style={{ fontWeight: 600 }}>{x.issue_id}</Link>: {x.text}</li>)}
            </ul>
          </>
        )}
      </Card>
    </div>
  );
}
