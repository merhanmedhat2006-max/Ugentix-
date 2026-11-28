import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { AgentIdentity } from '../../components/agents/AgentIdentity';
import { AiModeNote } from '../../components/agents/AiModeNote';
import { NoSettingsNote, SettingsFields } from '../../components/agents/SettingsFields';
import { BackLink } from '../../components/applications/DetailLists';
import { DemoNotice } from '../../components/applications/DemoNotice';
import { ApplicationStatusBadge } from '../../components/applications/StatusBadges';
import { Stepper } from '../../components/wizard/Stepper';
import { Alert, Button, Card, EmptyState, ErrorState, Input, LoadingState, Checkbox } from '../../components/ui';
import { AGENT_DETAILS, getAgentByType } from '../../config/agentDetails';
import { DATA_MODE } from '../../config/data';
import { AGENT_SETTING_DEFINITIONS, MAX_GOAL_LENGTH, SIMULATION_SETTING_DEFINITIONS, WIZARD_STEPS } from '../../config/testConfig';
import { useAsyncData } from '../../hooks/useAsyncData';
import { applicationService, getServiceErrorMessage } from '../../services/applications';
import { testService } from '../../services/tests';
import type { TestSubmissionResult } from '../../types/test';
import { buildRequest, initialState, validateGoal, validateStep, type WizardState } from './wizardState';
import '../../components/applications/applications.css';
import '../../components/wizard/wizard.css';

export function NewTestPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const apps = useAsyncData(() => applicationService.listApplications(), []);
  const [state, setState] = useState<WizardState>(() =>
    initialState(params.get('application_id'), (params.get('agents') ?? '').split(',').filter(Boolean)));
  const [step, setStep] = useState(0);
  const [maxReached, setMaxReached] = useState(0);
  const [stepError, setStepError] = useState<string>();
  const [goalInput, setGoalInput] = useState('');
  const [goalError, setGoalError] = useState<string>();
  const [showJson, setShowJson] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string>();
  const [result, setResult] = useState<TestSubmissionResult>();
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => { headingRef.current?.focus(); }, [step]);

  const patch = (p: Partial<WizardState>) => { setState((s) => ({ ...s, ...p })); setStepError(undefined); };
  const app = apps.data?.find((a) => a.application_id === state.application_id);
  const stepId = WIZARD_STEPS[step].id;

  function go(i: number) { setStepError(undefined); setStep(i); }
  function next() {
    const error = validateStep(stepId, state);
    if (error) { setStepError(error); return; }
    const n = step + 1;
    setMaxReached((m) => Math.max(m, n));
    go(n);
  }

  function addGoal() {
    const error = validateGoal(goalInput, state.testing_goals);
    setGoalError(error);
    if (error) return;
    patch({ testing_goals: [...state.testing_goals, goalInput.trim()] });
    setGoalInput('');
  }

  async function submit() {
    if (!app) return;
    setSubmitting(true);
    setSubmitError(undefined);
    try {
      setResult(await testService.submitTestConfiguration(buildRequest(state, app)));
    } catch (e) {
      setSubmitError(getServiceErrorMessage(e));
    } finally {
      setSubmitting(false);
    }
  }

  const selected = state.selected_types.map(getAgentByType);

  function body() {
    switch (stepId) {
      case 'application':
        if (apps.loading) return <LoadingState label="Loading applications…" />;
        if (apps.error != null) return <ErrorState message={getServiceErrorMessage(apps.error)} onRetry={apps.reload} />;
        if (!apps.data || apps.data.length === 0) {
          return <EmptyState title="No applications yet" description="Add an application first, then come back to configure a test." action={<Button to="/applications/new">Add Application</Button>} />;
        }
        return (
          <fieldset className="choice-fieldset" style={{ border: 0, padding: 0, margin: 0 }}>
            <legend className="sr-only">Application to test</legend>
            <ul className="choice-list">
              {apps.data.map((a) => (
                <li key={a.application_id}>
                  <label className={`choice${state.application_id === a.application_id ? ' is-selected' : ''}`}>
                    <input type="radio" name="application" checked={state.application_id === a.application_id} onChange={() => patch({ application_id: a.application_id })} />
                    <span>
                      <span className="choice__title">{a.application_name} </span><ApplicationStatusBadge status={a.status} /><br />
                      <span className="choice__sub">{a.target_url}</span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          </fieldset>
        );
      case 'goals':
        return (
          <div>
            <p style={{ marginTop: 0 }}>Describe what a user should try to do, for example "Find the contact page". Add as many goals as you need.</p>
            <div className="goal-add">
              <Input
                label="Testing goal" name="goal" value={goalInput} maxLength={MAX_GOAL_LENGTH} error={goalError}
                onChange={(e) => { setGoalInput(e.target.value); setGoalError(undefined); }}
                onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addGoal(); } }}
              />
              <Button variant="secondary" onClick={addGoal}>Add goal</Button>
            </div>
            {state.testing_goals.length > 0 && (
              <ul className="goal-list" aria-label="Testing goals">
                {state.testing_goals.map((g, i) => (
                  <li key={g}>
                    <span>{g}</span>
                    <Button variant="ghost" size="sm" aria-label={`Remove goal: ${g}`} onClick={() => patch({ testing_goals: state.testing_goals.filter((_, j) => j !== i) })}>Remove</Button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        );
      case 'agents':
        return (
          <fieldset style={{ border: 0, padding: 0, margin: 0 }}>
            <legend className="sr-only">AI agents</legend>
            <div className="agent-pick">
              {AGENT_DETAILS.map((a) => {
                const on = state.selected_types.includes(a.agent_type);
                return (
                  <label key={a.slug} className={`agent-pick__item${on ? ' is-selected' : ''}`} style={on ? { background: a.color } : undefined}>
                    <input type="checkbox" checked={on} onChange={() => patch({ selected_types: on ? state.selected_types.filter((t) => t !== a.agent_type) : [...state.selected_types, a.agent_type] })} />
                    <AgentIdentity image={a.image} name={a.name} role={a.role} color={a.color} />
                  </label>
                );
              })}
            </div>
            {DATA_MODE === 'mock' && <p className="settings-note" style={{ marginTop: 'var(--space-3)' }}>Agents are planned and not implemented yet. This selects them for the configuration only.</p>}
          </fieldset>
        );
      case 'agent_settings':
        return (
          <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
            {selected.map((a) => (
              <section key={a.slug} className="agent-setting-card" style={{ background: a.color }}>
                <AgentIdentity image={a.image} name={a.name} role={a.role} color="var(--color-white)" />
                <Checkbox
                  label={`Include ${a.name} in this test`} checked={state.agent_enabled[a.agent_type]}
                  onChange={(e) => patch({ agent_enabled: { ...state.agent_enabled, [a.agent_type]: e.target.checked } })}
                />
                {AGENT_SETTING_DEFINITIONS[a.agent_type].length > 0
                  ? <SettingsFields idPrefix={a.slug} definitions={AGENT_SETTING_DEFINITIONS[a.agent_type]} values={state.agent_settings[a.agent_type]} onChange={(v) => patch({ agent_settings: { ...state.agent_settings, [a.agent_type]: v } })} />
                  : <NoSettingsNote what="agent" />}
              </section>
            ))}
          </div>
        );
      case 'simulation_settings':
        return (
          <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
            <AiModeNote />
            {SIMULATION_SETTING_DEFINITIONS.length > 0
              ? <SettingsFields idPrefix="sim" definitions={SIMULATION_SETTING_DEFINITIONS} values={state.simulation_settings} onChange={(v) => patch({ simulation_settings: v })} />
              : <NoSettingsNote what="simulation" />}
          </div>
        );
      case 'review': {
        if (!app) return null;
        const request = buildRequest(state, app);
        return (
          <div className="review-grid">
            <div className="review-block"><h3>Application</h3><p style={{ margin: 0 }}>{app.application_name}<br /><span className="choice__sub">{app.target_url}</span></p></div>
            <div className="review-block"><h3>Testing goals</h3><ol className="plain-list">{state.testing_goals.map((g) => <li key={g}>{g}</li>)}</ol></div>
            <div className="review-block">
              <h3>AI agents</h3>
              <ul className="review-agents">
                {selected.map((a) => (
                  <li key={a.slug} style={{ background: a.color }}>
                    <AgentIdentity image={a.image} name={a.name} role={a.role} color="var(--color-white)" size="sm" />
                    <strong>{state.agent_enabled[a.agent_type] ? 'Enabled' : 'Disabled'}</strong>
                  </li>
                ))}
              </ul>
            </div>
            <div className="review-block"><h3>Settings</h3><p style={{ margin: 0 }}>Agent settings (including optional custom personas) and simulation settings are sent with the configuration. Unset fields use the engine defaults.</p></div>
            <div>
              <Button variant="secondary" size="sm" onClick={() => setShowJson((v) => !v)} aria-expanded={showJson}>{showJson ? 'Hide' : 'Show'} configuration as JSON</Button>
              {showJson && <pre className="json-preview" tabIndex={0}>{JSON.stringify(request, null, 2)}</pre>}
            </div>
          </div>
        );
      }
      default:
        return (
          <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
            {!result && <p style={{ margin: 0 }}>Submitting sends the configuration for <strong>{app?.application_name}</strong> through the service layer. A simulation is only started when the backend confirms it.</p>}
            {submitError && <Alert tone="error">{submitError}</Alert>}
            {result && (
              <Alert tone="success">
                <strong>Configuration submitted ({result.test_id}).</strong> {result.message}
                {!result.simulation_started && <> No simulation has started.</>}
              </Alert>
            )}
          </div>
        );
    }
  }

  const last = step === WIZARD_STEPS.length - 1;
  return (
    <div className="page" style={{ maxWidth: 860 }}>
      <BackLink to="/dashboard">Back to dashboard</BackLink>
      <div className="page-head"><div><h1>Start a New Test</h1><p>Configure a test in a few steps. Nothing is lost when you move between steps.</p></div></div>
      <DemoNotice />
      <Stepper steps={WIZARD_STEPS} current={step} maxReached={maxReached} onGo={go} />
      <Card padding="lg">
        <h2 ref={headingRef} tabIndex={-1} style={{ fontSize: 'var(--text-xl)', outline: 'none' }}>{WIZARD_STEPS[step].title}</h2>
        {stepError && <div style={{ marginBottom: 'var(--space-4)' }}><Alert tone="error">{stepError}</Alert></div>}
        {body()}
        <div className="wizard-nav">
          <div>{step > 0 && !result && <Button variant="secondary" onClick={() => go(step - 1)}>Back</Button>}</div>
          <div>
            {!last && <Button onClick={next}>{step === WIZARD_STEPS.length - 2 ? 'Continue to submit' : 'Next'}</Button>}
            {last && !result && <Button onClick={submit} loading={submitting} disabled={submitting || !app}>Submit configuration</Button>}
            {last && result && <Button onClick={() => navigate('/applications')}>Done</Button>}
          </div>
        </div>
      </Card>
      {!app && step > 0 && apps.data && <Alert tone="warning">The selected application no longer exists. <Link to="/tests/new">Start again</Link></Alert>}
    </div>
  );
}
