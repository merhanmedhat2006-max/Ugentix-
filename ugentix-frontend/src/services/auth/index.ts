import { AUTH_MODE } from '../../config/auth';
import type { AuthService } from './authService';
import { mockAuthService } from './mockAuthService';
import { realAuthService } from './realAuthService';

export type { AuthService } from './authService';

/** The service the UI uses. Chosen by config, so switching to the real backend needs no UI changes. */
export const authService: AuthService = AUTH_MODE === 'real' ? realAuthService : mockAuthService;

export function getAuthErrorMessage(error: unknown): string {
  const code = (error as { code?: string } | null)?.code;
  switch (code) {
    case 'invalid_credentials': return 'The email or password is not correct. Check them and try again.';
    case 'email_taken': return 'An account with this email already exists. Try logging in instead.';
    case 'invalid_or_expired_token': return 'This reset link is invalid or has expired. Request a new one.';
    case 'not_available': return 'Authentication is not available yet. The backend has not been built.';
    default: return 'Something went wrong. Please try again.';
  }
}
