import React, { useState } from 'react';
import {
  AtSign,
  BadgeCheck,
  BookmarkPlus,
  Building2,
  CheckCircle2,
  CheckSquare,
  Compass,
  Cpu,
  ExternalLink,
  FileCheck2,
  Globe,
  MapPin,
  RefreshCw,
  ScanSearch,
  Search,
  Send,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import { api } from '../api';
import { ScoreRing } from '../components/ScoreRing';
import { COUNTRIES_LIST, useApp } from '../context/AppContext';
import type { ExperienceLevelFilter, MatchResult } from '../types';

export const JobMatches: React.FC = () => {
  const {
    profile,
    preferences,
    setPreferences,
    huntResult,
    setHuntResult,
    setSelectedMatch,
    setActiveTailoredCv,
    setActiveTab,
    startExternalApply,
    refreshWorkspace,
    notify,
  } = useApp();

  const [sourceFilter, setSourceFilter] = useState<string>('all');
  const [textFilter, setTextFilter] = useState<string>('');
  const [onlyWithEmail, setOnlyWithEmail] = useState<boolean>(false);
  const [companyUrl, setCompanyUrl] = useState<string>('');
  const [scanningCompany, setScanningCompany] = useState(false);
  const [selectedJobIds, setSelectedJobIds] = useState<string[]>([]);
  const [scanningId, setScanningId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [bulkBusy, setBulkBusy] = useState(false);

  const runHuntWithPrefs = async (overridePrefs = preferences) => {
    if (!profile) {
      notify('Please add your CV or click a sample profession first.', 'error');
      setActiveTab('onboarding');
      return;
    }
    setBusy(true);
    try {
      const res = await api.huntJobs(profile, overridePrefs);
      setHuntResult(res);
      setSelectedJobIds([]);
      notify(
        `Showing ${res.matches.length} exact-fit jobs (excluded ${res.filtered_out_country} wrong-country & ${res.filtered_out_experience} mismatched-level roles).`,
        'success'
      );
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Job hunt failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleQuickCountryChange = (newCountry: string) => {
    const nextPrefs = {
      ...preferences,
      countries: [newCountry],
      strict_country_filter: newCountry !== 'Remote / Global',
    };
    setPreferences(nextPrefs);
    runHuntWithPrefs(nextPrefs);
  };

  const handleQuickExperienceChange = (lvl: ExperienceLevelFilter) => {
    const nextPrefs = { ...preferences, experience_level: lvl, strict_experience_filter: lvl !== 'any' };
    setPreferences(nextPrefs);
    runHuntWithPrefs(nextPrefs);
  };

  const handleScanPersonalCompanyUrl = async () => {
    if (!companyUrl.trim()) return notify('Paste any company careers website URL first.', 'error');
    setScanningCompany(true);
    try {
      const res = await api.scanCompanyUrl(companyUrl.trim(), profile);
      if (res.matches.length > 0) {
        const merged = [...res.matches, ...(huntResult?.matches || [])];
        setHuntResult(
          huntResult
            ? { ...huntResult, matches: merged, live_jobs_count: huntResult.live_jobs_count + res.matches.length }
            : {
                matches: res.matches,
                sources_queried: ['company_website'],
                source_counts: { company_website: res.matches.length },
                total_raw_fetched: res.matches.length,
                filtered_out_country: 0,
                filtered_out_experience: 0,
                deduplicated_count: 0,
                live_jobs_count: res.matches.length,
                verified_ats_count: res.matches.length,
                cache_hits: 0,
                missing_premium_aggregators: false,
                trace: { trace_id: 'scan', pipeline: 'company_url_scan', total_latency_ms: 0, steps: [], created_at: new Date().toISOString() },
              }
        );
        setCompanyUrl('');
        notify(res.message, 'success');
      } else {
        notify(res.message, 'info');
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Company scan failed', 'error');
    } finally {
      setScanningCompany(false);
    }
  };

  const handleScanEmail = async (m: MatchResult) => {
    setScanningId(m.job.id);
    try {
      const res = await api.extractEmailFromPage(m.job.apply_url, m.job.company, m.job.description);
      if (res.best_email && huntResult) {
        setHuntResult({
          ...huntResult,
          matches: huntResult.matches.map((item) =>
            item.job.id === m.job.id
              ? { ...item, job: { ...item.job, contact_email: res.best_email, email_source: res.email_source } }
              : item
          ),
        });
        notify(`Extracted verified email: ${res.best_email}`, 'success');
      } else {
        notify(res.note, 'info');
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Email scan failed', 'error');
    } finally {
      setScanningId(null);
    }
  };

  const handleBulkPrepare = async () => {
    if (!profile || !selectedJobIds.length) return;
    setBulkBusy(true);
    try {
      const chosen = matches.filter((m) => selectedJobIds.includes(m.job.id));
      const scores: Record<string, number> = {};
      chosen.forEach((m) => (scores[m.job.id] = m.total_score));
      const res = await api.bulkPrepare(profile, chosen.map((m) => m.job), scores, 'professional', true);
      await refreshWorkspace();
      notify(`Prepared ${res.prepared_count} tailored CVs & emails (${res.emails_found_count} emails extracted)!`, 'success');
      setActiveTab('outreach');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Bulk prepare failed', 'error');
    } finally {
      setBulkBusy(false);
    }
  };

  const handleSaveTracker = async (m: MatchResult) => {
    await api.createApplication({
      job_id: m.job.id,
      job_title: m.job.title,
      company: m.job.company,
      location: m.job.location,
      source: m.job.source,
      apply_url: m.job.apply_url,
      contact_email: m.job.contact_email,
      status: 'Saved',
      match_score: m.total_score,
    });
    await refreshWorkspace();
    notify(`Saved "${m.job.title}" to Kanban CRM`, 'success');
  };

  const matches = huntResult?.matches || [];
  const filtered = matches.filter((m) => {
    const srcOk = sourceFilter === 'all' || m.job.source.startsWith(sourceFilter);
    const emailOk = !onlyWithEmail || Boolean(m.job.contact_email);
    const q = textFilter.trim().toLowerCase();
    const txtOk =
      !q ||
      m.job.title.toLowerCase().includes(q) ||
      m.job.company.toLowerCase().includes(q) ||
      m.job.location.toLowerCase().includes(q) ||
      m.matched_skills.some((s) => s.toLowerCase().includes(q));
    return srcOk && emailOk && txtOk;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-2xl font-extrabold flex items-center gap-2">
            <Compass className="w-6 h-6 text-indigo-500" />
            Live 20+ Source Job Radar ({filtered.length})
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400">
            Strictly filtered to <strong>{preferences.countries.join(', ')}</strong> & matched to your{' '}
            <strong>{profile?.years_experience ?? 1}-year</strong> career stage with 6-dimension ATS scoring.
          </p>
        </div>
        <button
          disabled={busy}
          onClick={() => runHuntWithPrefs()}
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-xs sm:text-sm font-bold shadow-md shadow-indigo-600/20 disabled:opacity-60 transition"
        >
          <RefreshCw className={`w-4 h-4 ${busy ? 'animate-spin' : ''}`} />
          {busy ? 'Scanning 20+ Live Feeds...' : 'Scan 20+ Live Sources Now'}
        </button>
      </div>

      {/* Quick Filter & Company Website Scanner Bar */}
      <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-4 sm:p-5 space-y-3 shadow-sm">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={preferences.countries[0] || 'Remote / Global'}
            onChange={(e) => handleQuickCountryChange(e.target.value)}
            className="rounded-xl border border-indigo-200 dark:border-indigo-800 bg-indigo-50/70 dark:bg-indigo-950/50 px-3 py-2 text-xs font-bold text-indigo-800 dark:text-indigo-200"
          >
            {COUNTRIES_LIST.map((c) => (
              <option key={c} value={c}>
                Country: {c}
              </option>
            ))}
          </select>

          <select
            value={preferences.experience_level}
            onChange={(e) => handleQuickExperienceChange(e.target.value as ExperienceLevelFilter)}
            className="rounded-xl border border-emerald-200 dark:border-emerald-800 bg-emerald-50/70 dark:bg-emerald-950/50 px-3 py-2 text-xs font-bold text-emerald-800 dark:text-emerald-200"
          >
            <option value="auto">Level: Auto ({profile?.years_experience ?? 1} yr CV)</option>
            <option value="intern">Level: Intern / Fresh (0–1 yr)</option>
            <option value="entry">Level: Entry / Junior (0–2 yrs)</option>
            <option value="mid">Level: Mid (2–5 yrs)</option>
            <option value="senior">Level: Senior (5–8 yrs)</option>
            <option value="lead">Level: Lead / Principal (8+ yrs)</option>
            <option value="any">Level: All Levels</option>
          </select>

          <label className="flex items-center gap-1.5 text-xs font-semibold px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 cursor-pointer">
            <input type="checkbox" checked={onlyWithEmail} onChange={(e) => setOnlyWithEmail(e.target.checked)} />
            Direct Email Only
          </label>

          <div className="relative flex-1 min-w-[180px]">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
            <input
              value={textFilter}
              onChange={(e) => setTextFilter(e.target.value)}
              placeholder="Filter title, company, skill..."
              className="w-full pl-8 pr-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950"
            />
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
          <div className="relative flex-1">
            <Globe className="w-3.5 h-3.5 absolute left-3 top-2.5 text-emerald-500" />
            <input
              value={companyUrl}
              onChange={(e) => setCompanyUrl(e.target.value)}
              placeholder="Paste ANY company careers URL (e.g. boards.greenhouse.io/anthropic, jobs.ashbyhq.com/openai, or company.com/careers)"
              className="w-full pl-8 pr-3 py-2 text-xs rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950"
            />
          </div>
          <button
            disabled={scanningCompany}
            onClick={handleScanPersonalCompanyUrl}
            className="px-4 py-2 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-xs font-extrabold shrink-0 hover:opacity-90 transition"
          >
            {scanningCompany ? 'Scanning ATS...' : 'Scan Direct Employer URL'}
          </button>
        </div>
      </div>

      {huntResult?.missing_premium_aggregators && (
        <div className="rounded-2xl bg-gradient-to-r from-indigo-500/10 via-violet-500/10 to-cyan-500/10 border border-indigo-500/25 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="text-xs space-y-0.5">
            <div className="font-bold text-indigo-900 dark:text-cyan-300 flex items-center gap-1.5">
              <Cpu className="w-4 h-4 text-indigo-500" /> Unlock 10x More Live Roles from LinkedIn, Indeed, Glassdoor, DeepSeek & Grok
            </div>
            <p className="text-slate-600 dark:text-slate-300">
              16+ keyless ATS & public APIs are already active! Add optional free JSearch, SerpAPI, Gemini, Groq, DeepSeek, or xAI Grok keys in <strong>7. AI & API Hub</strong>.
            </p>
          </div>
          <button
            onClick={() => setActiveTab('toolkit')}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shrink-0"
          >
            Open AI & API Hub
          </button>
        </div>
      )}

      {/* Transparency & Bulk Bar */}
      {huntResult && (
        <div className="sticky top-12 z-20 flex flex-wrap items-center justify-between gap-3 bg-white/95 dark:bg-[#0D1324]/95 glass-panel p-3.5 rounded-2xl border border-indigo-500/30 shadow-md">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 font-bold border border-emerald-500/20">
              <ShieldCheck className="w-3.5 h-3.5" /> Fetched {huntResult.total_raw_fetched} raw → Blocked {huntResult.filtered_out_country} wrong-country & {huntResult.filtered_out_experience} wrong-seniority
            </span>
            <button
              onClick={() => setSelectedJobIds(filtered.slice(0, 5).map((m) => m.job.id))}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 font-bold hover:bg-slate-200 dark:hover:bg-slate-700 transition"
            >
              <CheckSquare className="w-3.5 h-3.5 text-indigo-500" /> Select Top 5
            </button>
            {selectedJobIds.length > 0 && (
              <button onClick={() => setSelectedJobIds([])} className="text-slate-500 hover:text-red-500 font-semibold">
                Clear ({selectedJobIds.length})
              </button>
            )}
          </div>
          <button
            disabled={bulkBusy || selectedJobIds.length === 0}
            onClick={handleBulkPrepare}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-extrabold disabled:opacity-45 transition"
          >
            <Send className="w-3.5 h-3.5" />
            {bulkBusy ? 'Tailoring Batch...' : `Bulk Tailor & Queue Outreach (${selectedJobIds.length})`}
          </button>
        </div>
      )}

      {/* Source Breakdown Pills */}
      {huntResult && (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            onClick={() => setSourceFilter('all')}
            className={`px-3 py-1 rounded-xl text-xs font-bold transition ${
              sourceFilter === 'all'
                ? 'bg-indigo-600 text-white'
                : 'bg-white dark:bg-[#0D1324] border border-slate-200 dark:border-slate-800'
            }`}
          >
            All Verified ({matches.length})
          </button>
          {Object.entries(huntResult.source_counts)
            .filter(([, c]) => c > 0)
            .map(([src, count]) => (
              <button
                key={src}
                onClick={() => setSourceFilter(src.split(' ')[0])}
                className={`px-2.5 py-1 rounded-xl text-xs font-semibold capitalize transition ${
                  sourceFilter === src.split(' ')[0]
                    ? 'bg-indigo-600 text-white'
                    : 'bg-white dark:bg-[#0D1324] border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300'
                }`}
              >
                {src}: {count}
              </button>
            ))}
        </div>
      )}

      {!filtered.length ? (
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-dashed border-slate-300 dark:border-slate-700 p-12 text-center space-y-3">
          <Compass className="w-11 h-11 mx-auto text-indigo-400" />
          <h3 className="font-display font-bold text-lg">Ready to Scan 20+ Live Job Channels</h3>
          <p className="text-xs sm:text-sm text-slate-500 max-w-lg mx-auto">
            Click <strong>Scan 20+ Live Sources Now</strong> above (or paste any direct Greenhouse/Ashby/Lever/employer careers URL) to pull and score live openings against your CV!
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filtered.map((m) => {
            const checked = selectedJobIds.includes(m.job.id);
            const synSet = new Set((m.synonym_skills || []).map((s) => s.toLowerCase()));
            const subBars = [
              { label: 'Hard Skills', val: m.hard_skills_score ?? m.skill_score },
              { label: 'Experience', val: m.experience_score },
              { label: 'Title Match', val: m.title_score },
              { label: 'Soft Skills', val: m.soft_skills_score ?? 85 },
              { label: 'ATS Parse', val: m.ats_parseability_score ?? 92 },
              { label: 'Impact', val: m.impact_metrics_score ?? 84 },
            ];

            return (
              <div
                key={m.job.id}
                className={`bg-white dark:bg-[#0D1324] rounded-3xl border p-5 sm:p-6 shadow-sm transition-all duration-200 space-y-4 ${
                  checked
                    ? 'border-indigo-500 ring-2 ring-indigo-500/30'
                    : 'border-slate-200 dark:border-slate-800 hover:border-indigo-400/60 hover:shadow-md'
                }`}
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                  <div className="flex items-start gap-3.5">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() =>
                        setSelectedJobIds((p) => (p.includes(m.job.id) ? p.filter((x) => x !== m.job.id) : [...p, m.job.id]))
                      }
                      className="mt-2 h-4 w-4 rounded text-indigo-600 cursor-pointer"
                    />
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-display text-lg font-extrabold">{m.job.title}</h3>
                        {m.match_grade && (
                          <span className="px-2.5 py-0.5 text-[11px] font-extrabold rounded-full bg-indigo-500/15 text-indigo-700 dark:text-cyan-300 border border-indigo-500/25">
                            {m.match_grade}
                          </span>
                        )}
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-sky-500/10 text-sky-700 dark:text-sky-300 border border-sky-500/20">
                          <BadgeCheck className="w-3 h-3" /> {m.job.verification_label}
                        </span>
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/20">
                          <CheckCircle2 className="w-3 h-3" /> {m.experience_fit_label}
                        </span>
                        {m.job.ats_platform && (
                          <span
                            title={m.job.ats_tip || ''}
                            className="px-2 py-0.5 text-[11px] font-semibold rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                          >
                            {m.job.ats_platform}
                          </span>
                        )}
                        {m.job.visa_sponsorship && (
                          <span className="px-2 py-0.5 text-[11px] font-bold rounded-md bg-violet-500/15 text-violet-700 dark:text-violet-300">
                            Visa / Relocation
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                        <span className="flex items-center gap-1 font-bold text-slate-800 dark:text-slate-100">
                          <Building2 className="w-3.5 h-3.5 text-indigo-500" /> {m.job.company}
                        </span>
                        <span className="flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5 text-cyan-500" /> {m.job.location} ({m.job.work_mode})
                        </span>
                        {(m.job.salary_text || m.salary_benchmark) && (
                          <span className="font-bold text-emerald-600 dark:text-emerald-400">
                            {m.job.salary_text || m.salary_benchmark}
                          </span>
                        )}
                        {m.job.contact_email && (
                          <span className="inline-flex items-center gap-1 font-mono text-[11px] px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-700 dark:text-emerald-300">
                            <AtSign className="w-3 h-3" /> {m.job.contact_email}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="shrink-0 self-end sm:self-start">
                    <ScoreRing score={m.total_score} size={78} strokeWidth={6.5} label="Exact Fit" />
                  </div>
                </div>

                {/* 6-Dimension Exact Sub-Scores Bar Strip */}
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/60 dark:border-slate-800/80">
                  {subBars.map((sb) => (
                    <div key={sb.label} className="space-y-1">
                      <div className="flex justify-between text-[10px] font-bold">
                        <span className="text-slate-500">{sb.label}</span>
                        <span className="font-mono text-slate-800 dark:text-slate-200">{Math.round(sb.val)}%</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${
                            sb.val >= 80 ? 'bg-emerald-500' : sb.val >= 65 ? 'bg-indigo-500' : 'bg-amber-500'
                          }`}
                          style={{ width: `${Math.min(100, Math.max(10, sb.val))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                <ul className="text-xs text-slate-600 dark:text-slate-300 space-y-1">
                  {m.reasons.map((r, i) => (
                    <li key={i}>• {r}</li>
                  ))}
                </ul>

                <div className="flex flex-wrap gap-1.5">
                  {m.matched_skills.slice(0, 9).map((s) => {
                    const isSyn = synSet.has(s.toLowerCase());
                    return (
                      <span
                        key={s}
                        className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${
                          isSyn
                            ? 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-300 border-cyan-500/25'
                            : 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/25'
                        }`}
                      >
                        {isSyn ? `≈ ${s}` : `✓ ${s}`}
                      </span>
                    );
                  })}
                  {m.missing_skills.slice(0, 4).map((s) => (
                    <span
                      key={s}
                      className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/25"
                    >
                      + Gap: {s}
                    </span>
                  ))}
                </div>

                {m.skill_gap_roadmap.length > 0 && (
                  <div className="rounded-2xl bg-indigo-500/5 dark:bg-indigo-950/25 border border-indigo-500/15 p-3 text-xs space-y-1">
                    <div className="font-bold flex items-center gap-1.5 text-indigo-600 dark:text-cyan-400">
                      <TrendingUp className="w-3.5 h-3.5" /> Exact Match Boost Roadmap
                    </div>
                    {m.skill_gap_roadmap.slice(0, 2).map((step) => (
                      <div key={step.skill} className="text-slate-600 dark:text-slate-300">
                        <strong>{step.skill}</strong> (+{step.estimated_boost}%): {step.suggestion}
                      </div>
                    ))}
                  </div>
                )}

                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                  <button
                    onClick={() => {
                      setSelectedMatch(m);
                      setActiveTailoredCv(null);
                      setActiveTab('tailor');
                    }}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-xs font-bold shadow-sm transition"
                  >
                    <FileCheck2 className="w-4 h-4" /> Tailor CV & Mock Interview
                  </button>
                  <button
                    onClick={() => {
                      setSelectedMatch(m);
                      setActiveTab('ats_scanner');
                    }}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-700 dark:text-cyan-300 border border-cyan-500/25 text-xs font-bold transition"
                  >
                    <ScanSearch className="w-3.5 h-3.5" /> Deep ATS Scan
                  </button>
                  <button
                    disabled={scanningId === m.job.id}
                    onClick={() => handleScanEmail(m)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition"
                  >
                    <Search className="w-3.5 h-3.5 text-indigo-500" /> {scanningId === m.job.id ? 'Scanning...' : 'Extract Email'}
                  </button>
                  <button
                    onClick={() => handleSaveTracker(m)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition"
                  >
                    <BookmarkPlus className="w-4 h-4" /> Save
                  </button>
                  {m.job.apply_url && (
                    <a
                      href={m.job.apply_url}
                      target="_blank"
                      rel="noreferrer"
                      onClick={() =>
                        startExternalApply({
                          job_id: m.job.id,
                          job_title: m.job.title,
                          company: m.job.company,
                          location: m.job.location,
                          source: m.job.source,
                          apply_url: m.job.apply_url,
                          contact_email: m.job.contact_email,
                          match_score: m.total_score,
                        })
                      }
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-xs font-extrabold ml-auto hover:opacity-90 transition"
                    >
                      Apply Directly <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
