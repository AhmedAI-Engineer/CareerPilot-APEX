import React, { useEffect, useState } from 'react';
import {
  Activity,
  Award,
  BarChart3,
  CheckCircle2,
  Database,
  Download,
  ShieldAlert,
  Trash2,
  Users,
} from 'lucide-react';
import { api } from '../api';
import { useApp } from '../context/AppContext';
import type { AnalyticsSummary } from '../types';

const COMPETITOR_ROWS = [
  {
    feature: '6-Vendor Enterprise ATS Parser Simulation (Workday, Taleo, Greenhouse, Lever, Ashby, iCIMS)',
    apex: '✓ Included Free',
    jobscan: '✓ ($49.95/mo)',
    teal: 'Partial',
    rezi: 'Formatting Only',
    simplify: '✗',
    jobright: 'Implicit Only',
  },
  {
    feature: '20+ Live Job Channels + Direct Employer Careers URL Scanner',
    apex: '✓ 20+ APIs & URLs',
    jobscan: '✗',
    teal: 'Board Extension',
    rezi: '✗',
    simplify: '✓',
    jobright: '✓ ($30–$40/mo)',
  },
  {
    feature: 'Strict Country Lock & Seniority Guard (Blocks 8-yr Roles for 1-yr CVs)',
    apex: '✓ Deterministic Guard',
    jobscan: '✗',
    teal: '✗',
    rezi: '✗',
    simplify: 'Basic Filter',
    jobright: 'Partial',
  },
  {
    feature: 'Zero-Fabrication Verifier + Prompt-Injection Sanitizer',
    apex: '✓ 100% Grounded',
    jobscan: '✗',
    teal: '✗',
    rezi: '✗',
    simplify: '✗',
    jobright: '✗',
  },
  {
    feature: '8-Provider Multi-LLM Router (Gemini, Groq, DeepSeek, Grok, OpenRouter, Ollama)',
    apex: '✓ Bring Any Free/OSS Key',
    jobscan: 'Locked Vendor',
    teal: 'Locked ($29/mo)',
    rezi: 'Locked ($29/mo)',
    simplify: 'Locked',
    jobright: 'Locked',
  },
  {
    feature: 'Throttled Personal SMTP Outreach + Auto-Attached Single-Column PDF + IMAP Sync',
    apex: '✓ 3 PDF Styles + SMTP/IMAP',
    jobscan: '✗',
    teal: 'Manual Track',
    rezi: 'PDF Only',
    simplify: '✗',
    jobright: '✗',
  },
  {
    feature: 'Chrome 1-Click ATS Form Autofill + STAR Mock Interview Coach + LinkedIn SEO',
    apex: '✓ All Included',
    jobscan: 'LinkedIn Add-on',
    teal: 'Chrome Saver',
    rezi: '✗',
    simplify: '✓ Autofill Focus',
    jobright: '✓ ($39/mo)',
  },
];

export const Analytics: React.FC = () => {
  const { setProfile, setHuntResult, systemHealth, refreshWorkspace, notify } = useApp();
  const [data, setData] = useState<AnalyticsSummary | null>(null);

  const load = () => api.getAnalytics().then(setData).catch(() => {});

  useEffect(() => {
    load();
  }, []);

  const handleExport = async () => {
    const dump = await api.exportPrivacyData();
    const blob = new Blob([JSON.stringify(dump, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'careerpilot-apex-workspace.json';
    a.click();
    URL.revokeObjectURL(url);
    notify('Exported all your workspace data as JSON.', 'success');
  };

  const handleDeleteAll = async () => {
    if (!window.confirm('Permanently delete your CV, tailored resumes, outreach logs, and tracker from this workspace?')) return;
    await api.deletePrivacyData();
    setProfile(null);
    setHuntResult(null);
    await refreshWorkspace();
    load();
    notify('Your private workspace data has been permanently deleted.', 'success');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-2xl font-extrabold flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-indigo-500" />
            Executive Insights, Market Benchmark & Agent Traces
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400">
            Live multi-tenant SaaS telemetry, competitor capability matrix, agent execution latency, and GDPR vault controls.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-bold"
          >
            <Download className="w-4 h-4" /> Export JSON
          </button>
          <button
            onClick={handleDeleteAll}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white text-xs font-bold"
          >
            <Trash2 className="w-4 h-4" /> Wipe Workspace
          </button>
        </div>
      </div>

      {/* Production Status Strip */}
      <div className="rounded-2xl bg-emerald-500/10 border border-emerald-500/25 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
        <span className="inline-flex items-center gap-1.5 font-bold text-emerald-800 dark:text-emerald-300">
          <Database className="w-4 h-4" /> {systemHealth?.db_mode || 'SQLite WAL Concurrent Mode'} • Sliding-Window Rate Guard & GZip Active
        </span>
        <span className="inline-flex items-center gap-4 text-emerald-700 dark:text-emerald-400 font-semibold">
          <span className="inline-flex items-center gap-1">
            <Users className="w-3.5 h-3.5" /> Isolated Tenant Workspaces: {data?.total_workspaces ?? 1}
          </span>
          <span>Cached Live Feeds: {data?.cache?.active_cached_feeds ?? 0}</span>
        </span>
      </div>

      {/* KPI Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5">
          <div className="text-xs font-semibold text-slate-500">Tracked Pipeline Roles</div>
          <div className="font-display text-3xl font-extrabold mt-1">{data?.total_applications ?? 0}</div>
        </div>
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5">
          <div className="text-xs font-semibold text-slate-500">Average Tailored ATS Score</div>
          <div className="font-display text-3xl font-extrabold mt-1 text-indigo-600 dark:text-cyan-400">{data?.avg_ats_score ?? 0}%</div>
        </div>
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5">
          <div className="text-xs font-semibold text-slate-500">Zero-Fabrication Faithfulness</div>
          <div className="font-display text-3xl font-extrabold mt-1 text-emerald-500">{data?.avg_faithfulness_score ?? 100}%</div>
        </div>
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5">
          <div className="text-xs font-semibold text-slate-500 flex items-center gap-1">
            <ShieldAlert className="w-3.5 h-3.5 text-amber-500" /> Prompt Injections Neutralized
          </div>
          <div className="font-display text-3xl font-extrabold mt-1">{data?.prompt_injections_blocked ?? 0}</div>
        </div>
      </div>

      {/* Built-in SaaS Market Competitor Matrix */}
      <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="font-display font-bold text-base flex items-center gap-2">
              <Award className="w-5 h-5 text-indigo-500" /> SaaS Market Competitive Advantage Matrix
            </h3>
            <p className="text-xs text-slate-500">
              How CareerPilot APEX compares against leading single-purpose SaaS competitors ($29–$50/mo each).
            </p>
          </div>
          <span className="inline-flex items-center gap-1 text-xs font-extrabold text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="w-4 h-4" /> Replaces $180+/mo of Fragmented Career Subscriptions
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-[10px] uppercase text-slate-500">
                <th className="py-2.5 pr-4">Capability</th>
                <th className="py-2.5 px-3 text-indigo-600 dark:text-cyan-400 font-extrabold">CareerPilot APEX</th>
                <th className="py-2.5 px-3">Jobscan</th>
                <th className="py-2.5 px-3">Teal / Huntr</th>
                <th className="py-2.5 px-3">Rezi</th>
                <th className="py-2.5 px-3">Simplify</th>
                <th className="py-2.5 pl-3">Jobright</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {COMPETITOR_ROWS.map((r) => (
                <tr key={r.feature} className="hover:bg-slate-50/70 dark:hover:bg-slate-900/40">
                  <td className="py-3 pr-4 font-semibold text-slate-800 dark:text-slate-200">{r.feature}</td>
                  <td className="py-3 px-3 font-extrabold text-emerald-600 dark:text-emerald-400">{r.apex}</td>
                  <td className="py-3 px-3 text-slate-500">{r.jobscan}</td>
                  <td className="py-3 px-3 text-slate-500">{r.teal}</td>
                  <td className="py-3 px-3 text-slate-500">{r.rezi}</td>
                  <td className="py-3 px-3 text-slate-500">{r.simplify}</td>
                  <td className="py-3 pl-3 text-slate-500">{r.jobright}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Multi-Agent Execution Traces */}
      <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-sm">
        <h3 className="font-display font-bold text-base flex items-center gap-2">
          <Activity className="w-5 h-5 text-indigo-500" />
          Multi-Agent Pipeline Latency & Verification Traces
        </h3>
        {!data?.traces?.length ? (
          <p className="text-xs text-slate-500">
            Run a live job scan or tailor a CV to inspect real-time agent orchestration latency and verification steps.
          </p>
        ) : (
          <div className="space-y-3">
            {data.traces.map((tr) => (
              <div key={tr.trace_id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/60 dark:border-slate-800 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono font-bold text-indigo-600 dark:text-cyan-400">
                    {tr.pipeline} ({tr.trace_id})
                  </span>
                  <span className="font-mono text-slate-500">{tr.total_latency_ms} ms</span>
                </div>
                <div className="space-y-1">
                  {tr.steps.map((st, idx) => (
                    <div key={idx} className="flex flex-col sm:flex-row sm:items-center justify-between text-xs gap-1">
                      <span>
                        <strong className="text-slate-800 dark:text-slate-200">{st.agent_name}</strong>: {st.summary}
                      </span>
                      <span className="text-slate-400 font-mono shrink-0">{st.latency_ms} ms</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
