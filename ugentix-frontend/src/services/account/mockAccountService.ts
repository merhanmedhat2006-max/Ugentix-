import { ServiceError } from '../../types/application';
import type { AppNotification, UserProfile, UserSettings } from '../../types/account';
import { mockSimulationService } from '../simulations/mockSimulationService';
import type { AccountService } from './accountService';

/**
 * MOCK account data. Demo only: no account exists, nothing is sent anywhere, and nothing is written to
 * localStorage, sessionStorage or cookies. Changes live in memory and reset when the page reloads.
 * Demo shortcut: a current password of "wrong" fails, to show the error state.
 */
const delay = (ms = 500) => new Promise<void>((r) => setTimeout(r, ms));

let profile: UserProfile = { full_name: 'Demo User', email: 'demo.user@example.com', profile_image_url: null };
let settings: UserSettings = {
  language: 'en',
  notification_preferences: { simulation_completed: true, simulation_failed: true, new_report_available: true, new_issue_detected: true },
};
const readIds = new Set<string>();
let seeded = false;

/** Demo notifications come from the demo simulations, so they match the other pages. Older ones start as read. */
async function build(): Promise<AppNotification[]> {
  const sims = await mockSimulationService.listSimulations();
  const details = await Promise.all(sims.filter((s) => s.simulation_status === 'completed' || s.simulation_status === 'failed').map((s) => mockSimulationService.getSimulation(s.simulation_id)));
  const out: AppNotification[] = [];
  details.forEach((d) => {
    const at = d.ended_at ?? d.started_at;
    const n = d.simulation_id.replace('sim_', '');
    out.push(d.simulation_status === 'failed'
      ? { notification_id: `notif_failed_${n}`, notification_type: 'simulation_failed', message: `Simulation ${d.simulation_id} on ${d.application_name} failed.`, created_at: at, is_read: false, link_to: `/simulations/${d.simulation_id}` }
      : { notification_id: `notif_completed_${n}`, notification_type: 'simulation_completed', message: `Simulation ${d.simulation_id} on ${d.application_name} completed.`, created_at: at, is_read: false, link_to: `/simulations/${d.simulation_id}` });
    out.push({ notification_id: `notif_report_${n}`, notification_type: 'new_report_available', message: `Report report_${n} is available for ${d.application_name}.`, created_at: at, is_read: false, link_to: `/reports/report_${n}` });
    d.issues.forEach((i) => out.push({ notification_id: `notif_issue_${i.issue_id}`, notification_type: 'new_issue_detected', message: `New issue ${i.issue_id} detected on ${d.application_name}.`, created_at: i.detected_at, is_read: false, link_to: `/issues/${i.issue_id}` }));
  });
  if (!seeded) { out.filter((n) => n.created_at < '2026-11-01').forEach((n) => readIds.add(n.notification_id)); seeded = true; }
  return out.map((n) => ({ ...n, is_read: readIds.has(n.notification_id) })).sort((a, b) => b.created_at.localeCompare(a.created_at));
}

export const mockAccountService: AccountService = {
  mode: 'mock',
  async getProfile() { await delay(200); return { ...profile }; },
  async updateProfile(next) {
    await delay();
    if (next.email.toLowerCase().startsWith('error@')) throw new ServiceError('unknown', 'Simulated server error.');
    profile = { ...profile, full_name: next.full_name.trim(), email: next.email.trim().toLowerCase() };
    return { ...profile };
  },
  async changePassword({ current_password }) {
    await delay();
    if (current_password === 'wrong') throw new ServiceError('unknown', 'Simulated: the current password is not correct.');
  },
  async getSettings() { await delay(200); return { ...settings, notification_preferences: { ...settings.notification_preferences } }; },
  async saveSettings(next) {
    await delay();
    settings = { ...next, notification_preferences: { ...next.notification_preferences } };
    return { ...settings, notification_preferences: { ...settings.notification_preferences } };
  },
  async listNotifications() { await delay(200); return build(); },
  async markNotificationRead(id) { await delay(100); readIds.add(id); },
  async markAllNotificationsRead() { await delay(100); (await build()).forEach((n) => readIds.add(n.notification_id)); },
};
