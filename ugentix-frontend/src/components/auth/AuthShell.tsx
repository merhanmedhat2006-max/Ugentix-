import type { ReactNode } from 'react';
import { Alert } from '../ui';
import { AGENT_PROFILES } from '../../config/agents';
import { AUTH_MODE } from '../../config/auth';
import './auth.css';

interface AuthShellProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
  /** Optional extra demo hint shown inside the mock-mode notice. */
  demoHint?: ReactNode;
}

/** Shared layout for authentication pages: pastel side panel (desktop) and a form card. */
export function AuthShell({ title, subtitle, children, footer, demoHint }: AuthShellProps) {
  const agent = AGENT_PROFILES.ExplorerAgent;
  return (
    <div className="auth">
      <aside className="auth__panel" aria-hidden="true">
        <img src={agent.image} alt="" />
        <p className="auth__panel-text">Test Smarter, Ship Stronger.</p>
      </aside>
      <div className="auth__main">
        <div className="auth__card">
          <h1 className="auth__title">{title}</h1>
          {subtitle && <p className="auth__subtitle">{subtitle}</p>}
          {AUTH_MODE === 'mock' && (
            <div className="auth__demo">
              <Alert tone="info">
                <strong>Demo mode.</strong> No real account is created or checked, nothing is saved, and no email is sent.
                {demoHint && <> {demoHint}</>}
              </Alert>
            </div>
          )}
          {children}
          {footer && <div className="auth__footer">{footer}</div>}
        </div>
      </div>
    </div>
  );
}
