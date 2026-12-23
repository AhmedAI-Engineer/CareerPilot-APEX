import React, { useState } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  Cpu,
  Globe2,
  Lock,
  Rocket,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  UserPlus,
  Zap,
} from 'lucide-react';
import { api } from '../api';
import { useApp } from '../context/AppContext';
import { BrandLogo } from './BrandLogo';
import { ScoreRing } from './ScoreRing';

export const LoginGate: React.FC = () => {
  const { handleAuthSuccess, setProfile, notify } = useApp();
  const [mode, setMode] = useState<'register' | 'login'>('register');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res =
        mode === 'register'
          ? await api.register(fullName.trim(), email.trim(), password)
          : await api.login(email.trim(), password);
      await handleAuthSuccess(res.token, res.user);
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Authentication failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleInstantLaunch = async (preloadSample: boolean = false) => {
    setBusy(true);
    try {
      const res = await api.startGuest();
      await handleAuthSuccess(res.token, res.user);
      if (preloadSample) {
        const sample = await api.loadSample('ai_engineer');
        setProfile(sample);
        notify('Instant Demo Workspace launched with sample profile — click Find Exact-Fit Jobs or Exact ATS Scanner!', 'success');
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Backend not reachable on port 8000', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#060913] text-white overflow-hidden relative">
      {/* Ambient Glowing Orbs */}
      <div className="pointer-events-none absolute -top-40 -left-32 w-[520px] h-[520px] rounded-full bg-indigo-600/25 blur-[130px]" />
      <div className="pointer-events-none absolute bottom-0 right-1/3 w-[440px] h-[440px] rounded-full bg-violet-600/20 blur-[130px]" />
      <div className="pointer-events-none absolute top-1/4 right-10 w-[340px] h-[340px] rounded-full bg-cyan-500/15 blur-[120px]" />

      {/* Left Hero Showcase */}
      <div className="lg:col-span-7 p-8 sm:p-12 lg:p-16 flex flex-col justify-between gap-8 relative z-10 border-b lg:border-b-0 lg:border-r border-white/10">
        <div className="flex items-center justify-between">
          <BrandLogo size="lg" lightText />
          <span className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-300 text-xs font-bold">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" /> v6.0 APEX • SaaS Production Ready
          </span>
        </div>

        <div className="space-y-6 max-w-2xl">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full shimmer-badge border border-indigo-400/30 text-xs font-bold text-indigo-200">
            <Sparkles className="w-3.5 h-3.5 text-cyan-300" />
            Unifies Jobscan + Teal + Rezi + Simplify + Careerflow + Jobright in One OS
          </div>

          <h1 className="font-display text-3xl sm:text-5xl font-extrabold leading-[1.12] tracking-tight">
            Land exact-fit roles faster with{' '}
            <span className="bg-gradient-to-r from-indigo-400 via-violet-300 to-cyan-300 bg-clip-text text-transparent">
              6-Vendor ATS Simulation
            </span>{' '}
            & 20+ Live Job APIs.
          </h1>

          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            Stop guessing why resumes disappear into black holes. CareerPilot APEX scans 20+ live job feeds & direct employer ATS boards, strictly filters out wrong-country & mismatched-seniority roles, simulates Workday/Taleo/Greenhouse parsing, and tailors 100% hallucination-free CVs powered by Gemini, Groq, DeepSeek, xAI Grok, OpenRouter & Ollama.
          </p>

          {/* Floating Interactive Score Preview Card */}
          <div className="p-4 sm:p-5 rounded-2xl bg-white/[0.04] border border-white/10 glass-panel flex flex-col sm:flex-row items-center gap-5 animate-float">
            <div className="flex items-center gap-4 shrink-0">
              <ScoreRing score={94.6} size={86} label="ATS Fit" delta={21.8} />
            </div>
            <div className="space-y-2 text-xs flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-2 py-0.5 rounded-md bg-emerald-500/20 text-emerald-300 font-bold border border-emerald-500/30">
                  Workday: 96% Pass
                </span>
                <span className="px-2 py-0.5 rounded-md bg-cyan-500/20 text-cyan-300 font-bold border border-cyan-500/30">
                  Greenhouse: 95% Pass
                </span>
                <span className="px-2 py-0.5 rounded-md bg-violet-500/20 text-violet-300 font-bold border border-violet-500/30">
                  Zero-Fabrication: 100%
                </span>
              </div>
              <p className="text-slate-300 leading-relaxed">
                <strong>Exact Keyword & Synonym Matrix:</strong> Automatically benchmarks Hard Skills, Soft Skills, Quantified Impact, Date-Span Parseability & Country/Seniority Fit before you click Apply.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs sm:text-sm text-slate-200 pt-1">
            <div className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>20+ Live Job APIs & Direct Employer URLs</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ScanSearch className="w-4 h-4 text-cyan-400 shrink-0" />
              <span>Exact 6-Vendor ATS Parser & Keyword Matrix</span>
            </div>
            <div className="flex items-center gap-2.5">
              <Cpu className="w-4 h-4 text-violet-400 shrink-0" />
              <span>Gemini, Groq, DeepSeek, Grok, OpenRouter & Ollama</span>
            </div>
            <div className="flex items-center gap-2.5">
              <Zap className="w-4 h-4 text-amber-400 shrink-0" />
              <span>Chrome Autofill, SMTP Outreach & IMAP Auto-Sync</span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-xs text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Multi-Tenant Isolated SQLite WAL
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Globe2 className="w-4 h-4 text-cyan-400" /> 35+ Countries & 12+ Profession Domains
          </span>
        </div>
      </div>

      {/* Right Action / Auth Panel */}
      <div className="lg:col-span-5 flex items-center justify-center p-6 sm:p-10 relative z-10">
        <div className="w-full max-w-md rounded-3xl bg-[#0D1326]/90 border border-white/10 shadow-2xl shadow-indigo-950/50 p-7 sm:p-8 space-y-5 glass-panel">
          {/* 1-Click Instant Demo CTA */}
          <div className="p-4 rounded-2xl bg-gradient-to-br from-indigo-600/25 via-violet-600/20 to-cyan-500/15 border border-indigo-400/30 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-extrabold uppercase tracking-wider text-cyan-300 flex items-center gap-1.5">
                <Rocket className="w-3.5 h-3.5" /> Fastest Way to Explore
              </span>
              <span className="text-[10px] font-bold text-indigo-200">No Signup Needed</span>
            </div>
            <button
              disabled={busy}
              onClick={() => handleInstantLaunch(true)}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-emerald-500 via-teal-500 to-cyan-500 hover:from-emerald-400 hover:to-cyan-400 text-slate-950 font-extrabold text-xs sm:text-sm flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/20 transition transform hover:scale-[1.01] disabled:opacity-60"
            >
              Launch Instant Demo Workspace <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          <div className="relative flex items-center justify-center">
            <div className="border-t border-white/10 w-full" />
            <span className="bg-[#0D1326] px-3 text-[11px] text-slate-400 whitespace-nowrap">
              or create your private workspace
            </span>
            <div className="border-t border-white/10 w-full" />
          </div>

          <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-900/90 border border-white/5 text-xs font-bold">
            <button
              type="button"
              onClick={() => setMode('register')}
              className={`py-2.5 rounded-lg transition ${
                mode === 'register' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              Create Account
            </button>
            <button
              type="button"
              onClick={() => setMode('login')}
              className={`py-2.5 rounded-lg transition ${
                mode === 'login' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              Sign In
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Full Name</label>
                <input
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Ahmad Awan"
                  className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
                />
              </div>
            )}
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Email Address</label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Password</label>
              <input
                required
                type="password"
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 6 characters"
                className="w-full rounded-xl border border-white/10 bg-slate-950/80 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <button
              disabled={busy}
              type="submit"
              className="w-full py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-sm font-bold flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/30 transition disabled:opacity-60"
            >
              {mode === 'register' ? <UserPlus className="w-4 h-4" /> : <Lock className="w-4 h-4" />}
              {busy ? 'Authenticating...' : mode === 'register' ? 'Create Private Workspace' : 'Sign In to Workspace'}
            </button>
          </form>

          <button
            disabled={busy}
            onClick={() => handleInstantLaunch(false)}
            className="w-full py-2.5 rounded-xl border border-white/10 hover:bg-white/5 text-xs font-semibold text-slate-300 flex items-center justify-center gap-1.5 transition"
          >
            Start Blank Guest Session (Upload Your Own CV)
          </button>
        </div>
      </div>
    </div>
  );
};
