import type {
  ATSScanReport,
  AnalyticsSummary,
  ApplicationRecord,
  ApplicationStatus,
  AuthResponse,
  BulletRewriteResponse,
  CandidateProfile,
  EmailAccountPublicStatus,
  EmailSourceType,
  HuntResponse,
  IntegrationKeysStatus,
  InterviewPrepPack,
  JobListing,
  LinkedInOptimizationResult,
  MatchResult,
  MockAnswerEvalResponse,
  NetworkContact,
  OutreachItem,
  PDFTemplateStyle,
  PlanTier,
  SavedAnswer,
  SearchPreferences,
  TailoredCV,
  UsageStatus,
  UserPublic,
} from './types';

const BASE = '/api';
const TOKEN_KEY = 'cp_auth_token_v4';

export function getAuthToken(): string {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function setAuthToken(tok: string): void {
  if (tok) localStorage.setItem(TOKEN_KEY, tok);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getAuthToken();
  const headers: Record<string, string> = {};
  if (!(options?.body instanceof FormData)) headers['Content-Type'] = 'application/json';
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: { ...headers, ...(options?.headers as Record<string, string> | undefined) },
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) msg = String(data.detail);
    } catch {
      // ignore non-json error
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  startGuest: () => request<AuthResponse>('/auth/guest', { method: 'POST' }),
  register: (full_name: string, email: string, password: string) =>
    request<AuthResponse>('/auth/register', { method: 'POST', body: JSON.stringify({ full_name, email, password }) }),
  login: (email: string, password: string) =>
    request<AuthResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => request<UserPublic>('/auth/me'),
  changePassword: (current_password: string, new_password: string) =>
    request<{ updated: boolean; message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({ current_password, new_password }),
    }),

  getUsage: () => request<UsageStatus>('/billing/usage'),
  upgradePlan: (plan: PlanTier) => request<UsageStatus>('/billing/upgrade', { method: 'POST', body: JSON.stringify({ plan }) }),

  getIntegrations: () => request<IntegrationKeysStatus>('/integrations'),
  saveIntegrations: (payload: Record<string, string>) =>
    request<IntegrationKeysStatus>('/integrations', { method: 'PUT', body: JSON.stringify(payload) }),

  health: () =>
    request<{
      status: string;
      version?: string;
      db_mode?: string;
      total_workspaces?: number;
      llm_mode: string;
      active_llm_count?: number;
      smtp_enabled: boolean;
      connected_email?: string;
      outreach_daily_limit: number;
    }>('/health'),

  listSamples: () => request<{ key: string; label: string; domain: string }[]>('/samples'),
  loadSample: (key: string) => request<CandidateProfile>(`/profile/sample/${key}`, { method: 'POST' }),

  createGuidedProfile: (payload: Record<string, string | number>) =>
    request<CandidateProfile>('/profile/guided', { method: 'POST', body: JSON.stringify(payload) }),

  uploadCv: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<CandidateProfile>('/profile/upload', { method: 'POST', body: form });
  },

  parseCvText: (text: string) =>
    request<CandidateProfile>('/profile/parse-text', { method: 'POST', body: JSON.stringify({ text }) }),

  getProfile: () => request<CandidateProfile | null>('/profile'),
  updateProfile: (profile: CandidateProfile) =>
    request<CandidateProfile>('/profile', { method: 'PUT', body: JSON.stringify(profile) }),

  huntJobs: (profile: CandidateProfile, preferences: SearchPreferences) =>
    request<HuntResponse>('/jobs/hunt', { method: 'POST', body: JSON.stringify({ profile, preferences }) }),

  scanCompanyUrl: (url: string, profile?: CandidateProfile | null) =>
    request<{ message: string; count: number; matches: MatchResult[] }>('/jobs/scan-company-url', {
      method: 'POST',
      body: JSON.stringify({ url, profile }),
    }),

  extractEmailFromPage: (apply_url: string, company: string, description: string = '') =>
    request<{ best_email: string; all_emails: string[]; email_source: EmailSourceType; note: string }>(
      '/jobs/extract-email',
      { method: 'POST', body: JSON.stringify({ apply_url, company, description }) }
    ),

  exactAtsScan: (
    profile: CandidateProfile,
    job_title: string,
    company: string,
    job_description: string,
    job_url: string = ''
  ) =>
    request<ATSScanReport>('/ats/scan', {
      method: 'POST',
      body: JSON.stringify({ profile, job_title, company, job_description, job_url }),
    }),

  rewriteBullet: (
    profile: CandidateProfile,
    bullet: string,
    target_role: string = '',
    target_keywords: string[] = []
  ) =>
    request<BulletRewriteResponse>('/ats/rewrite-bullet', {
      method: 'POST',
      body: JSON.stringify({ profile, bullet, target_role, target_keywords }),
    }),

  bulkPrepare: (
    profile: CandidateProfile,
    jobs: JobListing[],
    match_scores: Record<string, number>,
    tone: 'professional' | 'confident' | 'warm' = 'professional',
    scan_pages_for_email: boolean = true
  ) =>
    request<{ prepared_count: number; emails_found_count: number }>('/bulk/prepare', {
      method: 'POST',
      body: JSON.stringify({ profile, jobs, match_scores, tone, scan_pages_for_email }),
    }),

  tailorCv: (profile: CandidateProfile, job: JobListing, tone: 'professional' | 'confident' | 'warm' = 'professional') =>
    request<TailoredCV>('/tailor', { method: 'POST', body: JSON.stringify({ profile, job, tone }) }),

  tailoredPdfUrl: (cvId: string, template: PDFTemplateStyle = 'modern') =>
    `${BASE}/tailor/${cvId}/pdf?template=${template}&token=${encodeURIComponent(getAuthToken())}`,
  exportCsvUrl: () => `${BASE}/applications/export.csv?token=${encodeURIComponent(getAuthToken())}`,

  getEmailConfig: () => request<EmailAccountPublicStatus>('/email-config'),
  testAndSaveEmailConfig: (payload: Record<string, string | number>) =>
    request<{ verified: boolean; message: string; status: EmailAccountPublicStatus }>('/email-config/test', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  disconnectEmail: () => request<{ disconnected: boolean }>('/email-config', { method: 'DELETE' }),

  listApplications: () => request<ApplicationRecord[]>('/applications'),
  createApplication: (payload: Record<string, unknown>) =>
    request<ApplicationRecord>('/applications', { method: 'POST', body: JSON.stringify(payload) }),
  updateApplication: (id: string, payload: { status?: ApplicationStatus; notes?: string; follow_up_date?: string | null }) =>
    request<ApplicationRecord>(`/applications/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteApplication: (id: string) => request<{ deleted: boolean }>(`/applications/${id}`, { method: 'DELETE' }),

  listOutreach: () => request<OutreachItem[]>('/outreach'),
  enqueueOutreach: (payload: Record<string, unknown>) =>
    request<OutreachItem>('/outreach', { method: 'POST', body: JSON.stringify(payload) }),
  updateOutreach: (id: string, payload: Record<string, unknown>) =>
    request<OutreachItem>(`/outreach/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  approveOutreach: (itemIds: string[]) =>
    request<{ approved_count: number }>('/outreach/approve', { method: 'POST', body: JSON.stringify({ item_ids: itemIds, dry_run: true }) }),
  sendOutreach: (itemIds: string[], dryRun: boolean) =>
    request<{ processed_count: number; warnings: string[] }>('/outreach/send', { method: 'POST', body: JSON.stringify({ item_ids: itemIds, dry_run: dryRun }) }),
  deleteOutreach: (id: string) => request<{ deleted: boolean }>(`/outreach/${id}`, { method: 'DELETE' }),

  interviewPrep: (profile: CandidateProfile, job: JobListing, missing_skills: string[]) =>
    request<InterviewPrepPack>('/interview-prep', { method: 'POST', body: JSON.stringify({ profile, job, missing_skills }) }),
  evaluateMockAnswer: (question: string, answer: string, job_title: string, skills: string[]) =>
    request<MockAnswerEvalResponse>('/interview-prep/evaluate', { method: 'POST', body: JSON.stringify({ question, answer, job_title, skills }) }),

  listQaBank: () => request<SavedAnswer[]>('/qa-bank'),
  createQaAnswer: (payload: { category: SavedAnswer['category']; question: string; answer: string }) =>
    request<SavedAnswer>('/qa-bank', { method: 'POST', body: JSON.stringify(payload) }),
  deleteQaAnswer: (id: string) => request<{ deleted: boolean }>(`/qa-bank/${id}`, { method: 'DELETE' }),

  listContacts: () => request<NetworkContact[]>('/contacts'),
  createContact: (payload: Omit<NetworkContact, 'id' | 'updated_at'>) =>
    request<NetworkContact>('/contacts', { method: 'POST', body: JSON.stringify(payload) }),
  updateContact: (id: string, payload: Omit<NetworkContact, 'id' | 'updated_at'>) =>
    request<NetworkContact>(`/contacts/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteContact: (id: string) => request<{ deleted: boolean }>(`/contacts/${id}`, { method: 'DELETE' }),

  optimizeLinkedIn: (profile: CandidateProfile, target_role: string = '') =>
    request<LinkedInOptimizationResult>('/linkedin/optimize', {
      method: 'POST',
      body: JSON.stringify({ profile, target_role }),
    }),

  syncInboxConfirmations: () =>
    request<{ synced: boolean; updated_count: number; scanned_count: number; message: string }>('/tracker/sync-inbox', {
      method: 'POST',
    }),

  getAnalytics: () => request<AnalyticsSummary>('/analytics'),
  exportPrivacyData: () => request<Record<string, unknown>>('/privacy/export'),
  deletePrivacyData: () => request<{ deleted: boolean; message: string }>('/privacy/delete-all', { method: 'DELETE' }),
};
