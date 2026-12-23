import React from 'react';
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Compass,
  Cpu,
  Crown,
  FileCheck2,
  KanbanSquare,
  LogIn,
  LogOut,
  Mail,
  Moon,
  ScanSearch,
  Sparkles,
  Sun,
  UserCheck,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import type { NavTab } from '../types';
import { AuthModal } from './AuthModal';
import { BrandLogo } from './BrandLogo';
import { ReturnTrackerModal } from './ReturnTrackerModal';

const NAV_ITEMS: {
  id: NavTab;
  label: string;
  short: string;
  subtitle: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  { id: 'onboarding', label: '1. Profile & Filters', short: 'Profile', subtitle: 'CV, Country & Level', icon: UserCheck },
  { id: 'matches', label: '2. Live Job Radar', short: 'Radar', subtitle: '20+ Verified Channels', icon: Compass },
  { id: 'ats_scanner', label: '3. Exact ATS Scanner', short: 'ATS Scan', subtitle: '6-Vendor Simulator', icon: ScanSearch },
  { id: 'tailor', label: '4. AI Tailor & Coach', short: 'Tailor', subtitle: 'PDF & STAR Interview', icon: FileCheck2 },
  { id: 'outreach', label: '5. Email Outreach', short: 'Outreach', subtitle: 'SMTP & Auto-PDF', icon: Mail },
  { id: 'tracker', label: '6. Kanban CRM', short: 'Tracker', subtitle: 'Auto-Sync Pipeline', icon: KanbanSquare },
  { id: 'toolkit', label: '7. AI & API Hub', short: 'AI Hub', subtitle: '8 LLMs • LinkedIn • Q&A', icon: Cpu },
  { id: 'analytics', label: '8. Insights & Market', short: 'Insights', subtitle: 'Traces & Benchmark', icon: BarChart3 },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const {
    user,
    usage,
    backendVersionMismatch,
    setAuthModalOpen,
    logoutToNewGuest,
    activeTab,
    setActiveTab,
    darkMode,
    toggleDarkMode,
    systemHealth,
    profile,
    huntResult,
    activeTailoredCv,
    applications,
    outreachQueue,
    toasts,
  } = useApp();

  const steps = [
    { tab: 'onboarding' as NavTab, num: 1, title: 'CV & Country Guard', done: Boolean(profile) },
    { tab: 'matches' as NavTab, num: 2, title: '20+ Source Job Radar', done: Boolean(huntResult?.matches?.length) },
    { tab: 'ats_scanner' as NavTab, num: 3, title: 'Exact ATS Simulation', done: Boolean(activeTailoredCv || huntResult?.matches?.length) },
    { tab: 'tailor' as NavTab, num: 4, title: 'Tailored PDF & Coach', done: Boolean(activeTailoredCv) || applications.some((a) => Boolean(a.tailored_cv_id)) },
    { tab: 'outreach' as NavTab, num: 5, title: 'Outreach & CRM Track', done: applications.length > 0 || outreachQueue.some((o) => o.status === 'Sent' || o.status === 'Simulated') },
  ];

  const completedSteps = steps.filter((s) => s.done).length;
  const readinessPct = Math.round((completedSteps / steps.length) * 100);

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-50 dark:bg-[#060913] text-slate-900 dark:text-slate-100 aurora-mesh">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-[272px] lg:fixed lg:inset-y-0 border-r border-slate-200/80 dark:border-slate-800/80 bg-white/90 dark:bg-[#0B101E]/95 glass-panel z-30">
        <div className="p-5 border-b border-slate-200/80 dark:border-slate-800/80">
          <BrandLogo size="md" />
        </div>

        {/* Guided Career Readiness Progress Widget */}
        <div className="px-4 pt-4 pb-2">
          <div className="p-3 rounded-2xl bg-gradient-to-br from-indigo-500/10 via-violet-500/10 to-cyan-500/10 border border-indigo-500/20 space-y-2">
            <div className="flex items-center justify-between text-[11px] font-bold">
              <span className="text-indigo-700 dark:text-indigo-300 flex items-center gap-1">
                <Sparkles className="w-3.5 h-3.5" /> Launch Readiness
              </span>
              <span className="font-mono text-emerald-600 dark:text-emerald-400">{readinessPct}%</span>
            </div>
            <div className="h-1.5 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-violet-500 to-emerald-400 transition-all duration-700"
                style={{ width: `${Math.max(12, readinessPct)}%` }}
              />
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-2 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            const badge =
              item.id === 'matches' && huntResult?.matches?.length
                ? huntResult.matches.length
                : item.id === 'tracker' && applications.length > 0
                  ? applications.length
                  : item.id === 'outreach' && outreachQueue.length > 0
                    ? outreachQueue.length
                    : null;

            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-left transition-all duration-200 group ${
                  active
                    ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-600/25'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/70'
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div
                    className={`p-1.5 rounded-lg transition-colors ${
                      active
                        ? 'bg-white/20 text-white'
                        : 'bg-slate-100 dark:bg-slate-800/90 text-slate-500 dark:text-slate-400 group-hover:text-indigo-500'
                    }`}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                  </div>
                  <div className="min-w-0">
                    <div className="text-xs font-bold truncate">{item.label}</div>
                    <div className={`text-[10px] truncate ${active ? 'text-indigo-100' : 'text-slate-400 dark:text-slate-500'}`}>
                      {item.subtitle}
                    </div>
                  </div>
                </div>
                {badge !== null && (
                  <span
                    className={`px-2 py-0.5 text-[10px] rounded-full font-extrabold shrink-0 ${
                      active
                        ? 'bg-white/25 text-white'
                        : 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 border border-indigo-500/20'
                    }`}
                  >
                    {badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-200/80 dark:border-slate-800/80 space-y-3">
          <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs font-bold truncate">{profile?.full_name || user?.full_name || 'Private Workspace'}</p>
                <p className="text-[11px] text-indigo-600 dark:text-cyan-400 flex items-center gap-1 truncate font-semibold">
                  <Crown className="w-3 h-3 shrink-0" /> {usage?.plan_label || 'APEX Free Forever'}
                </p>
              </div>
              <button
                onClick={logoutToNewGuest}
                title="Sign out"
                className="p-1.5 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-500 transition"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
            {user?.is_guest && (
              <button
                onClick={() => setAuthModalOpen(true)}
                className="w-full py-1.5 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-[11px] font-bold flex items-center justify-center gap-1.5 shadow-sm transition"
              >
                <LogIn className="w-3 h-3" /> Save Permanent Account
              </button>
            )}
          </div>

          <div className="flex items-center justify-between gap-2 text-xs">
            <button
              onClick={() => setActiveTab('toolkit')}
              className="inline-flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400 font-semibold truncate hover:underline"
              title="Configure Gemini, Groq, DeepSeek, Grok, OpenRouter or Ollama"
            >
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse shrink-0" />
              <span className="truncate text-[11px]">
                {systemHealth?.version ? `v${systemHealth.version} • ${systemHealth.llm_mode}` : 'Connecting Engine...'}
              </span>
            </button>
            <button
              onClick={toggleDarkMode}
              aria-label="Toggle Theme"
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 transition shrink-0"
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 bg-white/90 dark:bg-[#0B101E]/90 glass-panel border-b border-slate-200 dark:border-slate-800">
        <BrandLogo size="sm" showTagline={false} />
        <div className="flex items-center gap-2">
          <button
            onClick={() => setAuthModalOpen(true)}
            className="px-2.5 py-1.5 rounded-xl bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 text-xs font-bold"
          >
            {user?.is_guest ? 'Save Account' : 'Workspace'}
          </button>
          <button onClick={toggleDarkMode} className="p-2 rounded-xl border border-slate-200 dark:border-slate-800">
            {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 lg:pl-[272px] pb-24 lg:pb-12">
        {backendVersionMismatch && (
          <div className="bg-red-600 text-white px-4 py-3 text-xs font-semibold flex items-center justify-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            Older CareerPilot backend detected on port 8000! Restart the backend from careerpilot-v5-ultimate/careerpilot/backend to activate v6.0 APEX.
          </div>
        )}

        {/* Clear Guided User Path Stepper */}
        <div className="sticky top-0 z-20 border-b border-slate-200/80 dark:border-slate-800/80 bg-white/85 dark:bg-[#080C18]/85 glass-panel">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-2 flex items-center justify-between gap-2 overflow-x-auto">
            <div className="flex items-center gap-1">
              {steps.map((s, idx) => {
                const isCurrent = activeTab === s.tab;
                return (
                  <React.Fragment key={s.num}>
                    <button
                      onClick={() => setActiveTab(s.tab)}
                      className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold whitespace-nowrap transition-all ${
                        isCurrent
                          ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-sm shadow-indigo-500/30'
                          : s.done
                            ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25 hover:bg-emerald-500/20'
                            : 'bg-slate-100 text-slate-600 dark:bg-slate-800/80 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800'
                      }`}
                    >
                      {s.done ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 dark:text-emerald-400" />
                      ) : (
                        <span className="w-4 h-4 rounded-full bg-black/10 dark:bg-white/10 inline-flex items-center justify-center text-[10px]">
                          {s.num}
                        </span>
                      )}
                      {s.title}
                    </button>
                    {idx < steps.length - 1 && (
                      <div className="hidden md:block w-2.5 h-[1.5px] bg-slate-200 dark:bg-slate-800 shrink-0" />
                    )}
                  </React.Fragment>
                );
              })}
            </div>

            <div className="hidden 2xl:flex items-center gap-2 shrink-0">
              <button
                onClick={() => setActiveTab('ats_scanner')}
                className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-cyan-500/10 text-cyan-700 dark:text-cyan-300 border border-cyan-500/25 hover:bg-cyan-500/20 transition flex items-center gap-1"
              >
                <ScanSearch className="w-3.5 h-3.5" /> Instant JD Scan
              </button>
            </div>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">{children}</div>
      </main>

      {/* Mobile Bottom Nav */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 dark:bg-[#0B101E]/95 glass-panel border-t border-slate-200 dark:border-slate-800 grid grid-cols-8">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex flex-col items-center justify-center py-2 text-[9px] font-bold ${
                active ? 'text-indigo-600 dark:text-cyan-400' : 'text-slate-500 dark:text-slate-400'
              }`}
            >
              <Icon className="w-4 h-4 mb-0.5" />
              {item.short}
            </button>
          );
        })}
      </nav>

      {/* Floating Toasts */}
      <div className="fixed top-4 right-4 z-50 space-y-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`animate-scale-in px-4 py-3 rounded-2xl shadow-xl text-xs sm:text-sm font-semibold border glass-panel ${
              t.type === 'error'
                ? 'bg-red-50/95 border-red-200 text-red-800 dark:bg-red-950/90 dark:border-red-800 dark:text-red-200'
                : t.type === 'success'
                  ? 'bg-emerald-50/95 border-emerald-200 text-emerald-800 dark:bg-emerald-950/90 dark:border-emerald-800 dark:text-emerald-200'
                  : 'bg-white/95 border-slate-200 text-slate-800 dark:bg-slate-900/95 dark:border-slate-700 dark:text-slate-100'
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
      <AuthModal />
      <ReturnTrackerModal />
    </div>
  );
};
