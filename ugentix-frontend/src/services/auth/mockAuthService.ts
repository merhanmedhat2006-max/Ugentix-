import { AuthError, type AuthUser } from '../../types/auth';
import { MOCK_RESET_TOKEN } from '../../config/auth';
import type { AuthService } from './authService';

/**
 * MOCK authentication. This is a demo only:
 * - nothing is verified, no account is created, and nothing is sent by email;
 * - nothing is written to localStorage, sessionStorage or cookies, and passwords are never kept;
 * - results are simulated after a short delay so loading states can be tested.
 *
 * Demo shortcuts for testing error states:
 * - login with an email starting "wrong@" fails with invalid credentials;
 * - login/signup/forgot with an email starting "error@" fails with a server error;
 * - signup with an email starting "taken@" fails because the email is taken;
 * - reset password with the token "expired" fails; "demo" succeeds.
 */
const delay = (ms = 700) => new Promise<void>((resolve) => setTimeout(resolve, ms));

const nameFromEmail = (email: string) => email.split('@')[0];

export const mockAuthService: AuthService = {
  mode: 'mock',

  async login({ email }) {
    await delay();
    const e = email.trim().toLowerCase();
    if (e.startsWith('error@')) throw new AuthError('server_error', 'Simulated server error.');
    if (e.startsWith('wrong@')) throw new AuthError('invalid_credentials', 'Simulated invalid credentials.');
    const user: AuthUser = { full_name: nameFromEmail(e), email: e };
    return user;
  },

  async signup({ full_name, email }) {
    await delay();
    const e = email.trim().toLowerCase();
    if (e.startsWith('error@')) throw new AuthError('server_error', 'Simulated server error.');
    if (e.startsWith('taken@')) throw new AuthError('email_taken', 'Simulated: this email is already registered.');
    const user: AuthUser = { full_name: full_name.trim(), email: e };
    return user;
  },

  async requestPasswordReset({ email }) {
    await delay();
    if (email.trim().toLowerCase().startsWith('error@')) throw new AuthError('server_error', 'Simulated server error.');
  },

  async resetPassword({ reset_token }) {
    await delay();
    if (reset_token === 'expired') throw new AuthError('invalid_or_expired_token', 'Simulated expired token.');
    if (reset_token !== MOCK_RESET_TOKEN) throw new AuthError('invalid_or_expired_token', 'Simulated invalid token.');
  },
};
