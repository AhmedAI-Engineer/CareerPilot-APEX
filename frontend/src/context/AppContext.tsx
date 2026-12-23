import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getAuthToken, setAuthToken } from '../api';
import type {
  ATSScanReport,
  ApplicationRecord,
  CandidateProfile,
  EmailAccountPublicStatus,
  HuntResponse,
  IntegrationKeysStatus,
  MatchResult,
  NavTab,
  OutreachItem,
  PendingExternalApply,
  SearchPreferences,
  TailoredCV,
  UsageStatus,
  UserPublic,
} from '../types';

export const COUNTRIES_LIST = [
  'Remote / Global',
  'Australia',
  'Austria',
  'Bahrain',
  'Belgium',
  'Brazil',
  'Canada',
  'Denmark',
  'Egypt',
  'Europe',
  'France',
  'Germany',
  'India',
  'Ireland',
  'Italy',
  'Japan',
  'Kuwait',
  'Malaysia',
  'Netherlands',
  'New Zealand',
  'Norway',
  'Oman',
  'Pakistan',
  'Poland',
  'Qatar',
  'Saudi Arabia',
  'Singapore',
  'South Africa',
  'Spain',
  'Sweden',
  'Switzerland',
  'Turkey',
  'UAE',
  'United Kingdom',
  'United States',
];

export const ALL_JOB_SOURCES: { id: string; label: string; kind: 'Global' | 'ATS' | 'Board' }[] = [
  { id: 'jsearch', label: 'LinkedIn & Indeed (JSearch)', kind: 'Global' },
  { id: 'serpapi', label: 'Google Jobs / Bayt (SerpAPI)', kind: 'Global' },
  { id: 'jooble', label: 'Jooble (60+ Countries)', kind: 'Global' },
  { id: 'adzuna', label: 'Adzuna Global', kind: 'Global' },
  { id: 'findwork', label: 'Findwork Dev', kind: 'Global' },
  { id: 'greenhouse', label: 'Greenhouse ATS (18+ Unicorns)', kind: 'ATS' },
  { id: 'ashby', label: 'Ashby ATS (OpenAI, Perplexity...)', kind: 'ATS' },
  { id: 'lever', label: 'Lever ATS (Mistral, Spotify...)', kind: 'ATS' },
  { id: 'workable', label: 'Workable ATS (Tabby, HuggingFace...)', kind: 'ATS' },
  { id: 'smartrecruiters', label: 'SmartRecruiters (Visa, Bosch...)', kind: 'ATS' },
  { id: 'recruitee', label: 'Recruitee ATS', kind: 'ATS' },
  { id: 'remotive', label: 'Remotive', kind: 'Board' },
  { id: 'weworkremotely', label: 'WeWorkRemotely Live', kind: 'Board' },
  { id: 'workingnomads', label: 'WorkingNomads API', kind: 'Board' },
  { id: 'hackernews', label: 'YC / HackerNews Official', kind: 'Board' },
  { id: 'jobicy', label: 'Jobicy Remote', kind: 'Board' },
  { id: 'himalayas', label: 'Himalayas', kind: 'Board' },
  { id: 'arbeitnow', label: 'Arbeitnow EU / Visa', kind: 'Board' },
  { id: 'remoteok', label: 'RemoteOK', kind: 'Board' },
  { id: 'themuse', label: 'The Muse', kind: 'Board' },
];

const DEFAULT_PREFS: SearchPreferences = {
  target_titles: [],
  countries: ['Remote / Global'],
  cities: [],
  work_modes: ['remote', 'hybrid', 'onsite'],
  strict_country_filter: true,
  include_worldwide_remote: false,
  strict_experience_filter: true,
  experience_level: 'auto',
  max_years_above_cv: 2,
  visa_sponsorship: false,
  min_match_score: 0,
  max_jobs: 50,
  sources: ALL_JOB_SOURCES.map((s) => s.id),
  custom_company_urls: [],
  include_regional_verified_portals: true,
};

interface Toast {
  id: number;
  message: string;
  type: 'success' | 'error' | 'info';
}

interface AppContextValue {
  user: UserPublic | null;
  usage: UsageStatus | null;
  integrations: IntegrationKeysStatus | null;
  backendVersionMismatch: boolean;
  isAuthenticated: boolean;
  pendingApply: PendingExternalApply | null;
  returnPromptOpen: boolean;
  startExternalApply: (job: PendingExternalApply) => void;
  dismissReturnPrompt: () => void;
  confirmExternalApply: () => Promise<void>;
  authModalOpen: boolean;
  setAuthModalOpen: (v: boolean) => void;
  handleAuthSuccess: (token: string, user: UserPublic) => Promise<void>;
  logoutToNewGuest: () => Promise<void>;
  activeTab: NavTab;
  setActiveTab: (tab: NavTab) => void;
  darkMode: boolean;
  toggleDarkMode: () => void;
  systemHealth: {
    version?: string;
    db_mode?: string;
    total_workspaces?: number;
    llm_mode: string;
    active_llm_count?: number;
    smtp_enabled: boolean;
    connected_email?: string;
    outreach_daily_limit: number;
  } | null;
  emailStatus: EmailAccountPublicStatus | null;
  profile: CandidateProfile | null;
  setProfile: (p: CandidateProfile | null) => void;
  preferences: SearchPreferences;
  setPreferences: React.Dispatch<React.SetStateAction<SearchPreferences>>;
  huntResult: HuntResponse | null;
  setHuntResult: (r: HuntResponse | null) => void;
  selectedMatch: MatchResult | null;
  setSelectedMatch: (m: MatchResult | null) => void;
  activeTailoredCv: TailoredCV | null;
  setActiveTailoredCv: (cv: TailoredCV | null) => void;
  activeAtsReport: ATSScanReport | null;
  setActiveAtsReport: (r: ATSScanReport | null) => void;
  applications: ApplicationRecord[];
  outreachQueue: OutreachItem[];
  refreshWorkspace: () => Promise<void>;
  notify: (message: string, type?: 'success' | 'error' | 'info') => void;
  toasts: Toast[];
}

const AppContext = createContext<AppContextValue | null>(null);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [usage, setUsage] = useState<UsageStatus | null>(null);
  const [integrations, setIntegrations] = useState<IntegrationKeysStatus | null>(null);
  const [backendVersionMismatch, setBackendVersionMismatch] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => Boolean(getAuthToken()));
  const [pendingApply, setPendingApply] = useState<PendingExternalApply | null>(null);
  const [returnPromptOpen, setReturnPromptOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<NavTab>('onboarding');
  const [darkMode, setDarkMode] = useState<boolean>(() => localStorage.getItem('cp_theme') !== 'light');
  const [systemHealth, setSystemHealth] = useState<AppContextValue['systemHealth']>(null);
  const [emailStatus, setEmailStatus] = useState<EmailAccountPublicStatus | null>(null);
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [preferences, setPreferences] = useState<SearchPreferences>(() => {
    try {
      const saved = localStorage.getItem('cp_prefs_v6_apex');
      return saved ? { ...DEFAULT_PREFS, ...JSON.parse(saved) } : DEFAULT_PREFS;
    } catch {
      return DEFAULT_PREFS;
    }
  });
  const [huntResult, setHuntResult] = useState<HuntResponse | null>(null);
  const [selectedMatch, setSelectedMatch] = useState<MatchResult | null>(null);
  const [activeTailoredCv, setActiveTailoredCv] = useState<TailoredCV | null>(null);
  const [activeAtsReport, setActiveAtsReport] = useState<ATSScanReport | null>(null);
  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [outreachQueue, setOutreachQueue] = useState<OutreachItem[]>([]);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = useCallback((message: string, type: 'success' | 'error' | 'info' = 'info') => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 5200);
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
    localStorage.setItem('cp_theme', darkMode ? 'dark' : 'light');
  }, [darkMode]);

  useEffect(() => {
    localStorage.setItem('cp_prefs_v6_apex', JSON.stringify(preferences));
  }, [preferences]);

  const refreshWorkspace = useCallback(async () => {
    try {
      const h = await api.health();
      setSystemHealth(h);
      if (!h.version || (!h.version.startsWith('5.') && !h.version.startsWith('6.'))) {
        setBackendVersionMismatch(true);
        return;
      }
      setBackendVersionMismatch(false);

      if (!getAuthToken()) {
        setIsAuthenticated(false);
        return;
      }
      const me = await api.me();
      setUser(me);
      setIsAuthenticated(true);
      const [prof, apps, out, em, usg, integ] = await Promise.all([
        api.getProfile(),
        api.listApplications(),
        api.listOutreach(),
        api.getEmailConfig(),
        api.getUsage(),
        api.getIntegrations(),
      ]);
      setProfile(prof);
      setApplications(apps);
      setOutreachQueue(out);
      setEmailStatus(em);
      setUsage(usg);
      setIntegrations(integ);
    } catch {
      // Backend starting or offline
    }
  }, []);

  useEffect(() => {
    refreshWorkspace();
  }, [refreshWorkspace]);

  useEffect(() => {
    const onFocus = () => {
      if (pendingApply) setReturnPromptOpen(true);
    };
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, [pendingApply]);

  const startExternalApply = (job: PendingExternalApply) => {
    setPendingApply(job);
    setReturnPromptOpen(false);
  };

  const dismissReturnPrompt = () => {
    setReturnPromptOpen(false);
    setPendingApply(null);
  };

  const confirmExternalApply = async () => {
    if (!pendingApply) return;
    try {
      const followUp = new Date(Date.now() + 6 * 86400 * 1000).toISOString().slice(0, 10);
      const created = await api.createApplication({
        job_id: pendingApply.job_id,
        job_title: pendingApply.job_title,
        company: pendingApply.company,
        location: pendingApply.location,
        source: pendingApply.source,
        apply_url: pendingApply.apply_url,
        contact_email: pendingApply.contact_email,
        status: 'Applied',
        match_score: pendingApply.match_score,
        notes: 'Submitted on external company portal (confirmed via Return Tracker)',
      });
      await api.updateApplication(created.id, { status: 'Applied', follow_up_date: followUp });
      await refreshWorkspace();
      notify(`Marked ${pendingApply.company} as APPLIED & set 6-day follow-up (${followUp})!`, 'success');
    } catch {
      notify('Could not update tracker card.', 'error');
    } finally {
      setReturnPromptOpen(false);
      setPendingApply(null);
    }
  };

  const handleAuthSuccess = async (token: string, newUser: UserPublic) => {
    setAuthToken(token);
    setUser(newUser);
    setIsAuthenticated(true);
    setAuthModalOpen(false);
    setHuntResult(null);
    setSelectedMatch(null);
    setActiveTailoredCv(null);
    await refreshWorkspace();
    notify(`Welcome to CareerPilot APEX, ${newUser.full_name}!`, 'success');
  };

  const logoutToNewGuest = async () => {
    setAuthToken('');
    setUser(null);
    setIsAuthenticated(false);
    setProfile(null);
    setHuntResult(null);
    setApplications([]);
    setOutreachQueue([]);
    notify('Signed out cleanly.', 'info');
  };

  return (
    <AppContext.Provider
      value={{
        user,
        usage,
        integrations,
        backendVersionMismatch,
        isAuthenticated,
        pendingApply,
        returnPromptOpen,
        startExternalApply,
        dismissReturnPrompt,
        confirmExternalApply,
        authModalOpen,
        setAuthModalOpen,
        handleAuthSuccess,
        logoutToNewGuest,
        activeTab,
        setActiveTab,
        darkMode,
        toggleDarkMode: () => setDarkMode((d) => !d),
        systemHealth,
        emailStatus,
        profile,
        setProfile,
        preferences,
        setPreferences,
        huntResult,
        setHuntResult,
        selectedMatch,
        setSelectedMatch,
        activeTailoredCv,
        setActiveTailoredCv,
        activeAtsReport,
        setActiveAtsReport,
        applications,
        outreachQueue,
        refreshWorkspace,
        notify,
        toasts,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
