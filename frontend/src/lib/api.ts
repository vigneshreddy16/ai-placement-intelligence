import type {
  AdminMetrics,
  ApplicationRecord,
  ApplicationStatus,
  AuthResponse,
  DashboardStats,
  IntegrationStatus,
  NotificationItem,
  Opportunity,
  Reminder,
  StudentProfile,
  StudentProfileUpdate,
  SubmissionResult,
  User,
} from '../types';

const TOKEN_KEY = 'placement_intel_token';

export function normalizeApiBase(raw: string | undefined): string {
  const trimmed = (raw || '/api').trim().replace(/\/+$/, '');
  if (!trimmed || trimmed === '/api') return '/api';
  const withProto =
    trimmed.startsWith('http://') || trimmed.startsWith('https://') || trimmed.startsWith('/')
      ? trimmed
      : `https://${trimmed}`;
  return withProto.endsWith('/api') ? withProto : `${withProto}/api`;
}

const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE_URL);

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || body.message || detail;
    } catch {
      // ignore non-json body
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export const api = {
  health: () =>
    request<{
      status: string;
      app: string;
      claude_configured: boolean;
      telegram_configured: boolean;
      gmail_oauth_configured: boolean;
    }>('/health'),

  register: (payload: { email: string; full_name: string; password: string }) =>
    request<AuthResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  me: () => request<User>('/auth/me'),

  getProfile: () => request<StudentProfile>('/profile'),

  updateProfile: (payload: StudentProfileUpdate) =>
    request<StudentProfile>('/profile', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  listOpportunities: (params?: {
    search?: string;
    eligibility_status?: string;
    opportunity_type?: string;
    saved_only?: boolean;
    upcoming_hours?: number;
    sort_by?: string;
  }) => {
    const q = new URLSearchParams();
    if (params?.search) q.set('search', params.search);
    if (params?.eligibility_status) q.set('eligibility_status', params.eligibility_status);
    if (params?.opportunity_type) q.set('opportunity_type', params.opportunity_type);
    if (params?.saved_only) q.set('saved_only', 'true');
    if (params?.upcoming_hours) q.set('upcoming_hours', String(params.upcoming_hours));
    if (params?.sort_by) q.set('sort_by', params.sort_by);
    const qs = q.toString();
    return request<Opportunity[]>(`/opportunities${qs ? `?${qs}` : ''}`);
  },

  getOpportunity: (id: string) => request<Opportunity>(`/opportunities/${id}`),

  submitOpportunity: (payload: {
    source_type: 'web_text' | 'web_url' | 'linkedin' | 'whatsapp_forward';
    raw_text?: string;
    source_url?: string;
    source_label?: string;
  }) =>
    request<SubmissionResult>('/opportunities/submit', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  saveOpportunity: (id: string) =>
    request<{ saved: boolean }>(`/opportunities/${id}/save`, { method: 'POST' }),

  unsaveOpportunity: (id: string) =>
    request<{ saved: boolean }>(`/opportunities/${id}/save`, { method: 'DELETE' }),

  reEvaluateOpportunity: (id: string) =>
    request<Opportunity>(`/opportunities/${id}/re-evaluate`, { method: 'POST' }),

  listApplications: () => request<ApplicationRecord[]>('/applications'),

  upsertApplication: (payload: {
    opportunity_id: string;
    status: ApplicationStatus;
    notes?: string;
    applied_at?: string;
    assessment_date?: string;
    interview_date?: string;
  }) =>
    request<ApplicationRecord>('/applications', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateApplication: (
    id: string,
    payload: {
      status?: ApplicationStatus;
      notes?: string;
      applied_at?: string;
      assessment_date?: string;
      interview_date?: string;
    }
  ) =>
    request<ApplicationRecord>(`/applications/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteApplication: (id: string) =>
    request<{ deleted: boolean }>(`/applications/${id}`, { method: 'DELETE' }),

  getDashboardStats: () => request<DashboardStats>('/applications/stats/dashboard'),

  listReminders: () => request<Reminder[]>('/reminders'),

  createCustomReminder: (payload: { opportunity_id: string; trigger_at: string; custom_note?: string }) =>
    request<Reminder>('/reminders/custom', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteReminder: (id: string) =>
    request<{ deleted: boolean }>(`/reminders/${id}`, { method: 'DELETE' }),

  dispatchDueReminders: () =>
    request<{ dispatched: number }>('/reminders/dispatch-due', { method: 'POST' }),

  listNotifications: () => request<NotificationItem[]>('/notifications'),

  markNotificationRead: (id: string) =>
    request<{ id: string; is_read: boolean }>(`/notifications/${id}/read`, { method: 'POST' }),

  markAllNotificationsRead: () =>
    request<{ all_read: boolean }>('/notifications/read-all', { method: 'POST' }),

  listIntegrations: () => request<IntegrationStatus[]>('/integrations'),

  createTelegramLinkCode: () =>
    request<IntegrationStatus>('/integrations/telegram/link-code', { method: 'POST' }),

  simulateTelegramForward: (payload: { text: string; forwarded_from?: string }) =>
    request<SubmissionResult>('/integrations/telegram/simulate-forward', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  disconnectTelegram: () =>
    request<{ disconnected: boolean }>('/integrations/telegram', { method: 'DELETE' }),

  connectGmail: () => request<{ auth_url: string }>('/integrations/gmail/connect'),

  syncGmail: () =>
    request<{ synced: number; mode: string; detail?: string }>('/integrations/gmail/sync', {
      method: 'POST',
    }),

  simulateGmailSync: (payload: { text: string; forwarded_from?: string }) =>
    request<SubmissionResult>('/integrations/gmail/simulate-sync', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  disconnectGmail: () =>
    request<{ disconnected: boolean }>('/integrations/gmail', { method: 'DELETE' }),

  getAdminMetrics: () => request<AdminMetrics>('/admin/metrics'),

  listAdminOpportunities: (filterMode: 'all' | 'needs_review' | 'has_conflict' | 'archived' = 'all') =>
    request<Opportunity[]>(`/admin/opportunities?filter_mode=${filterMode}`),

  patchAdminOpportunity: (id: string, payload: Record<string, unknown>) =>
    request<Opportunity>(`/admin/opportunities/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  mergeAdminDuplicates: (primaryId: string, duplicateId: string) =>
    request<Opportunity>('/admin/opportunities/merge', {
      method: 'POST',
      body: JSON.stringify({
        primary_opportunity_id: primaryId,
        duplicate_opportunity_id: duplicateId,
      }),
    }),
};
