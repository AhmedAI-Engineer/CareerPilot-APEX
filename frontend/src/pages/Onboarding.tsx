import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  FileText,
  Globe2,
  Plus,
  ScanSearch,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Upload,
  Wand2,
  X,
} from 'lucide-react';
import { api } from '../api';
import { ScoreRing } from '../components/ScoreRing';
import { ALL_JOB_SOURCES, COUNTRIES_LIST, useApp } from '../context/AppContext';
import type { ExperienceLevelFilter, WorkMode } from '../types';

export const Onboarding: React.FC = () => {
  const { profile, setProfile, preferences, setPreferences, setHuntResult, setActiveTab, notify } = useApp();

  const [cvMode, setCvMode] = useState<'upload' | 'guided' | 'paste'>('upload');
  const [samples, setSamples] = useState<{ key: string; label: string; domain: string }[]>([]);
  const [pastedText, setPastedText] = useState('');
  const [newSkill, setNewSkill] = useState('');
  const [titleInput, setTitleInput] = useState(preferences.target_titles.join(', '));
  const [countrySearch, setCountrySearch] = useState('');
  const [busy, setBusy] = useState(false);

  const [gName, setGName] = useState('');
  const [gEmail, setGEmail] = useState('');
  const [gPhone, setGPhone] = useState('');
  const [gLocation, setGLocation] = useState('');
  const [gTitle, setGTitle] = useState('');
  const [gYears, setGYears] = useState(1);
  const [gSkills, setGSkills] = useState('');
  const [gRecentRole, setGRecentRole] = useState('');
  const [gRecentCompany, setGRecentCompany] = useState('');
  const [gAchievements, setGAchievements] = useState('');
  const [gEducation, setGEducation] = useState('');
  const [gCerts, setGCerts] = useState('');

  useEffect(() => {
    api.listSamples().then(setSamples).catch(() => {});
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const parsed = await api.uploadCv(file);
      setProfile(parsed);
      setTitleInput(parsed.headline.split('|')[0].trim());
      notify(`Parsed CV for ${parsed.full_name} (${parsed.years_experience} yr exp • ${parsed.profession_domain}).`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Upload failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleGuidedSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!gName.trim() || !gTitle.trim()) return notify('Please enter your name and job title.', 'error');
    setBusy(true);
    try {
      const created = await api.createGuidedProfile({
        full_name: gName,
        email: gEmail,
        phone: gPhone,
        location: gLocation,
        job_title: gTitle,
        years_experience: gYears,
        skills_csv: gSkills,
        recent_role: gRecentRole,
        recent_company: gRecentCompany,
        recent_achievements: gAchievements,
        education: gEducation,
        certifications: gCerts,
      });
      setProfile(created);
      setTitleInput(gTitle);
      notify(`Profile built! Base CV Strength: ${created.cv_strength?.score ?? 80}/100`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Could not build profile', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleParseText = async () => {
    if (pastedText.trim().length < 20) return notify('Paste a few lines of your CV first.', 'error');
    setBusy(true);
    try {
      const parsed = await api.parseCvText(pastedText);
      setProfile(parsed);
      setTitleInput(parsed.headline.split('|')[0].trim());
      notify(`Extracted ${parsed.skills.length} verified skills (${parsed.years_experience} yr exp).`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Parse failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleLoadSample = async (key: string) => {
    setBusy(true);
    try {
      const parsed = await api.loadSample(key);
      setProfile(parsed);
      setTitleInput(parsed.headline.split('|')[0].trim());
      notify(`Loaded ${parsed.full_name} (${parsed.years_experience} yr exp • ${parsed.profession_domain})`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Sample load failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const toggleCountry = (country: string) => {
    setPreferences((prev) => {
      if (country === 'Remote / Global') {
        return { ...prev, countries: ['Remote / Global'], strict_country_filter: false, include_worldwide_remote: true };
      }
      const withoutGlobal = prev.countries.filter((c) => c !== 'Remote / Global');
      const exists = withoutGlobal.includes(country);
      const next = exists ? withoutGlobal.filter((c) => c !== country) : [...withoutGlobal, country];
      if (!next.length) {
        return { ...prev, countries: ['Remote / Global'], strict_country_filter: false, include_worldwide_remote: true };
      }
      return { ...prev, countries: next, strict_country_filter: true };
    });
  };

  const resetCountriesToGlobal = () => {
    setPreferences((prev) => ({
      ...prev,
      countries: ['Remote / Global'],
      strict_country_filter: false,
      include_worldwide_remote: true,
    }));
  };

  const toggleWorkMode = (mode: WorkMode) => {
    setPreferences((prev) => {
      const exists = prev.work_modes.includes(mode);
      const next = exists ? prev.work_modes.filter((m) => m !== mode) : [...prev.work_modes, mode];
      return { ...prev, work_modes: next.length ? next : ['remote', 'hybrid', 'onsite'] };
    });
  };

  const toggleSource = (srcId: string) => {
    setPreferences((prev) => {
      const exists = prev.sources.includes(srcId);
      const next = exists ? prev.sources.filter((s) => s !== srcId) : [...prev.sources, srcId];
      return { ...prev, sources: next.length ? next : ['greenhouse', 'remotive'] };
    });
  };

  const addSkill = () => {
    const s = newSkill.trim();
    if (!s || !profile) return;
    if (!profile.skills.includes(s)) setProfile({ ...profile, skills: [...profile.skills, s] });
    setNewSkill('');
  };

  const handleStartHunt = async () => {
    if (!profile) return notify('Upload your CV or click one of the 8 profession samples below first!', 'error');
    setBusy(true);
    try {
      const updatedPrefs = {
        ...preferences,
        target_titles: titleInput
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
      };
      setPreferences(updatedPrefs);
      const savedProfile = await api.updateProfile(profile);
      setProfile(savedProfile);
      const res = await api.huntJobs(savedProfile, updatedPrefs);
      setHuntResult(res);
      notify(
        `Matched ${res.matches.length} exact-fit roles in ${updatedPrefs.countries.join(', ')} (blocked ${res.filtered_out_country} wrong-country & ${res.filtered_out_experience} wrong-seniority)!`,
        'success'
      );
      setActiveTab('matches');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Job hunt failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const filteredCountries = COUNTRIES_LIST.filter((c) => c.toLowerCase().includes(countrySearch.toLowerCase()));

  return (
    <div className="space-y-6">
      {/* Flagship Hero Card */}
      <div className="rounded-3xl bg-gradient-to-br from-indigo-700 via-violet-800 to-[#0B1022] text-white p-6 sm:p-8 shadow-xl border border-white/10 relative overflow-hidden">
        <div className="pointer-events-none absolute -right-20 -bottom-20 w-80 h-80 rounded-full bg-cyan-400/15 blur-3xl" />
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 relative z-10">
          <div className="space-y-2.5 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wider bg-white/15 border border-white/20 px-3 py-1 rounded-full">
              <Sparkles className="w-3.5 h-3.5 text-cyan-300" /> CareerPilot APEX v6.0 • 20+ Live Job Channels & 8-LLM AI Router
            </span>
            <h2 className="font-display text-2xl sm:text-3xl font-extrabold tracking-tight leading-tight">
              Your Autonomous Career Copilot — Exact-Country Jobs & 6-Vendor ATS Precision.
            </h2>
            <p className="text-xs sm:text-sm text-indigo-100 leading-relaxed">
              Upload your CV (or load a 1-click persona), lock in your target country & seniority guard, and let CareerPilot hunt 20+ live job feeds, simulate Workday/Taleo/Greenhouse ATS scores, and generate 100% grounded single-column PDF resumes.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2.5 shrink-0 text-xs">
            <div className="p-3.5 rounded-2xl bg-white/10 border border-white/15 backdrop-blur">
              <div className="text-xl font-extrabold text-cyan-300">20+</div>
              <div className="text-[11px] text-indigo-100 font-semibold">Live Job & ATS Channels</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-white/10 border border-white/15 backdrop-blur">
              <div className="text-xl font-extrabold text-emerald-300">6 Vendors</div>
              <div className="text-[11px] text-indigo-100 font-semibold">Exact ATS Simulation</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-white/10 border border-white/15 backdrop-blur">
              <div className="text-xl font-extrabold text-violet-200">8 LLMs</div>
              <div className="text-[11px] text-indigo-100 font-semibold">Gemini • Groq • DeepSeek • Grok</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-white/10 border border-white/15 backdrop-blur">
              <div className="text-xl font-extrabold text-amber-300">100%</div>
              <div className="text-[11px] text-indigo-100 font-semibold">Zero-Fabrication Verified</div>
            </div>
          </div>
        </div>
      </div>

      {/* Live Ready Profile Card at Top when Profile Exists */}
      {profile && (
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border-2 border-indigo-500/40 p-5 sm:p-6 space-y-4 shadow-md animate-scale-in">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              {profile.cv_strength && (
                <ScoreRing score={profile.cv_strength.score} size={76} strokeWidth={6.5} label="CV Health" />
              )}
              <div>
                <span className="inline-flex items-center gap-1.5 text-xs font-extrabold text-emerald-600 dark:text-emerald-400">
                  <CheckCircle2 className="w-4 h-4" /> Profile Active • {profile.profession_domain} • {profile.years_experience} yr(s) exp
                </span>
                <h3 className="font-display text-xl font-extrabold mt-0.5">{profile.full_name}</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {profile.headline} {profile.cv_strength?.tips?.[0] ? `• Tip: ${profile.cv_strength.tips[0]}` : ''}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap gap-2.5">
              <button
                onClick={() => setActiveTab('ats_scanner')}
                className="inline-flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-700 dark:text-cyan-300 border border-cyan-500/30 text-xs sm:text-sm font-extrabold transition"
              >
                <ScanSearch className="w-4 h-4" /> Instant JD vs CV ATS Scan
              </button>
              <button
                disabled={busy}
                onClick={handleStartHunt}
                className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-xs sm:text-sm font-extrabold shadow-lg shadow-indigo-600/25 animate-pulse-glow transition disabled:opacity-60"
              >
                {busy ? 'Scanning 20+ Live Sources...' : `Find Exact-Fit Jobs (${preferences.countries.join(', ')})`}
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 pt-2 border-t border-slate-100 dark:border-slate-800">
            <input
              value={profile.full_name}
              onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              placeholder="Full Name"
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm font-medium"
            />
            <input
              value={profile.headline}
              onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
              placeholder="Target Headline"
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm font-medium"
            />
            <input
              value={profile.email}
              onChange={(e) => setProfile({ ...profile, email: e.target.value })}
              placeholder="Your Email"
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm font-medium"
            />
            <label className="flex items-center justify-between rounded-xl border border-indigo-500/30 bg-indigo-500/5 px-3 py-2 text-xs font-bold">
              <span>Experience (Yrs):</span>
              <input
                type="number"
                min={0}
                max={40}
                value={profile.years_experience}
                onChange={(e) => setProfile({ ...profile, years_experience: Math.max(0, Number(e.target.value) || 0) })}
                className="w-16 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 py-1 text-center font-extrabold"
              />
            </label>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-bold text-slate-500 uppercase">
                Verified Ground-Truth Skills ({profile.skills.length})
              </label>
              <span className="text-[11px] font-bold text-emerald-600 dark:text-emerald-400 inline-flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5" /> Zero-Fabrication Protected
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5 mb-2.5">
              {profile.skills.map((sk) => (
                <span
                  key={sk}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800/90 border border-slate-200/70 dark:border-slate-700"
                >
                  {sk}
                  <button
                    onClick={() => setProfile({ ...profile, skills: profile.skills.filter((s) => s !== sk) })}
                    className="hover:text-red-500"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2 max-w-sm">
              <input
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && addSkill()}
                placeholder="Add verified skill..."
                className="flex-1 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs"
              />
              <button
                onClick={addSkill}
                className="px-3.5 py-1.5 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-xs font-bold flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Step 1: CV Input */}
        <div className="lg:col-span-7 bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5 sm:p-6 space-y-5 shadow-sm">
          <div>
            <h3 className="font-display text-lg font-bold flex items-center gap-2">
              <Upload className="w-5 h-5 text-indigo-500" />
              Step 1: Import or Build Your Master CV
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Upload PDF/DOCX, use the 60-second Guided Builder, or test with 1 of 8 global profession personas.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-2 p-1 rounded-xl bg-slate-100 dark:bg-slate-900 text-xs font-bold">
            <button
              onClick={() => setCvMode('upload')}
              className={`py-2.5 rounded-lg flex items-center justify-center gap-1.5 transition ${
                cvMode === 'upload' ? 'bg-white dark:bg-[#0D1324] shadow-sm text-indigo-600 dark:text-cyan-400' : 'text-slate-500'
              }`}
            >
              <Upload className="w-3.5 h-3.5" /> Upload PDF/DOCX
            </button>
            <button
              onClick={() => setCvMode('guided')}
              className={`py-2.5 rounded-lg flex items-center justify-center gap-1.5 transition ${
                cvMode === 'guided' ? 'bg-white dark:bg-[#0D1324] shadow-sm text-indigo-600 dark:text-cyan-400' : 'text-slate-500'
              }`}
            >
              <Wand2 className="w-3.5 h-3.5" /> Guided Builder
            </button>
            <button
              onClick={() => setCvMode('paste')}
              className={`py-2.5 rounded-lg flex items-center justify-center gap-1.5 transition ${
                cvMode === 'paste' ? 'bg-white dark:bg-[#0D1324] shadow-sm text-indigo-600 dark:text-cyan-400' : 'text-slate-500'
              }`}
            >
              <ClipboardList className="w-3.5 h-3.5" /> Paste Resume
            </button>
          </div>

          {cvMode === 'upload' && (
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 dark:border-slate-700 hover:border-indigo-500 rounded-2xl p-8 cursor-pointer transition bg-slate-50/70 dark:bg-slate-900/40 group">
              <div className="h-12 w-12 rounded-2xl bg-indigo-500/10 text-indigo-500 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                <FileText className="w-6 h-6" />
              </div>
              <span className="text-sm font-extrabold">Click to Upload PDF, Word DOCX, or TXT</span>
              <span className="text-xs text-slate-500 mt-1">
                Instant Base ATS Parseability Check + Automatic Seniority & Domain Detection
              </span>
              <input type="file" accept=".pdf,.docx,.txt" onChange={handleFileUpload} className="hidden" />
            </label>
          )}

          {cvMode === 'guided' && (
            <form
              onSubmit={handleGuidedSubmit}
              className="space-y-3 bg-slate-50 dark:bg-slate-900/50 p-4 rounded-2xl border border-slate-200 dark:border-slate-800"
            >
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <input required value={gName} onChange={(e) => setGName(e.target.value)} placeholder="Full Name *" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input required value={gTitle} onChange={(e) => setGTitle(e.target.value)} placeholder="Your Profession / Job Title *" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input value={gEmail} onChange={(e) => setGEmail(e.target.value)} placeholder="Email Address" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input value={gPhone} onChange={(e) => setGPhone(e.target.value)} placeholder="Phone Number" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input value={gLocation} onChange={(e) => setGLocation(e.target.value)} placeholder="City & Country (e.g. Dubai, UAE)" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input type="number" min={0} max={45} value={gYears} onChange={(e) => setGYears(Number(e.target.value) || 0)} placeholder="Years of Experience" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
              <input value={gSkills} onChange={(e) => setGSkills(e.target.value)} placeholder="Core Skills (comma-separated)" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <input value={gRecentRole} onChange={(e) => setGRecentRole(e.target.value)} placeholder="Most Recent Role" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input value={gRecentCompany} onChange={(e) => setGRecentCompany(e.target.value)} placeholder="Employer Name" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
              <textarea rows={2} value={gAchievements} onChange={(e) => setGAchievements(e.target.value)} placeholder="Key quantified achievements (one per line)" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <input value={gEducation} onChange={(e) => setGEducation(e.target.value)} placeholder="Education (e.g. B.S. Computer Science)" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
                <input value={gCerts} onChange={(e) => setGCerts(e.target.value)} placeholder="Certifications / Licenses" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
              <button disabled={busy} type="submit" className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold">
                {busy ? 'Creating...' : 'Build Master Profile'}
              </button>
            </form>
          )}

          {cvMode === 'paste' && (
            <div className="space-y-2">
              <textarea
                rows={5}
                value={pastedText}
                onChange={(e) => setPastedText(e.target.value)}
                placeholder="Paste your full resume text here..."
                className="w-full rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm"
              />
              <button
                disabled={busy}
                onClick={handleParseText}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white"
              >
                Parse Resume Text
              </button>
            </div>
          )}

          <div className="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
            <label className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Or instant-load 1 of 8 realistic profession personas:
            </label>
            <div className="flex flex-wrap gap-2">
              {samples.map((s) => (
                <button
                  key={s.key}
                  disabled={busy}
                  onClick={() => handleLoadSample(s.key)}
                  className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-700 dark:text-cyan-300 border border-indigo-500/25 transition"
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Step 2: Strict LinkedIn-Style Filters */}
        <div className="lg:col-span-5 bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5 sm:p-6 space-y-4 shadow-sm">
          <div>
            <h3 className="font-display text-lg font-bold flex items-center gap-2">
              <SlidersHorizontal className="w-5 h-5 text-indigo-500" />
              Step 2: Strict Country & Seniority Guard
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Eliminates out-of-country listings and blocks over-senior roles automatically.
            </p>
          </div>

          <div>
            <label className="block text-xs font-bold mb-1">Target Role Titles (comma-separated)</label>
            <input
              value={titleInput}
              onChange={(e) => setTitleInput(e.target.value)}
              placeholder="e.g. AI Engineer, Machine Learning, Registered Nurse"
              className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-xs font-bold flex items-center gap-1">
                <Globe2 className="w-3.5 h-3.5 text-indigo-500" /> Target Country ({preferences.countries.join(', ')})
              </label>
              <button onClick={resetCountriesToGlobal} className="text-[11px] font-bold text-indigo-500 hover:underline">
                Reset to Global
              </button>
            </div>
            <div className="relative mb-2">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
              <input
                value={countrySearch}
                onChange={(e) => setCountrySearch(e.target.value)}
                placeholder="Search 35+ countries (UAE, USA, UK, Germany, Saudi...)"
                className="w-full pl-8 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950"
              />
            </div>
            <div className="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto p-1">
              {filteredCountries.map((c) => {
                const selected = preferences.countries.includes(c);
                return (
                  <button
                    key={c}
                    onClick={() => toggleCountry(c)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition ${
                      selected
                        ? 'bg-indigo-600 text-white border-indigo-600'
                        : 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
                    }`}
                  >
                    {c}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold mb-1">Seniority & Experience Guard</label>
            <select
              value={preferences.experience_level}
              onChange={(e) => setPreferences((p) => ({ ...p, experience_level: e.target.value as ExperienceLevelFilter }))}
              className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs font-bold"
            >
              <option value="auto">Auto-Match My CV Experience ({profile?.years_experience ?? 1} yr — Recommended)</option>
              <option value="intern">Intern / Fresh Graduate (0–1 yr)</option>
              <option value="entry">Entry / Junior Level (0–2 yrs)</option>
              <option value="mid">Mid-Level (2–5 yrs)</option>
              <option value="senior">Senior Level (5–8 yrs)</option>
              <option value="lead">Lead / Principal / Director (8+ yrs)</option>
              <option value="any">Show All Seniority Tiers</option>
            </select>
          </div>

          <div className="space-y-2 p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 text-xs">
            <label className="flex items-center gap-2 font-bold cursor-pointer text-emerald-900 dark:text-emerald-200">
              <input
                type="checkbox"
                checked={preferences.strict_country_filter}
                onChange={(e) => setPreferences((p) => ({ ...p, strict_country_filter: e.target.checked }))}
              />
              Strict Country Lock (Hide out-of-country listings)
            </label>
            <label className="flex items-center gap-2 font-bold cursor-pointer text-emerald-900 dark:text-emerald-200">
              <input
                type="checkbox"
                checked={preferences.strict_experience_filter}
                onChange={(e) => setPreferences((p) => ({ ...p, strict_experience_filter: e.target.checked }))}
              />
              Strict Seniority Guard (Block 8+ yr roles for 1-yr CVs)
            </label>
            <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={preferences.include_worldwide_remote}
                onChange={(e) => setPreferences((p) => ({ ...p, include_worldwide_remote: e.target.checked }))}
              />
              Include "Work From Anywhere / Global Remote"
            </label>
            <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={preferences.visa_sponsorship}
                onChange={(e) => setPreferences((p) => ({ ...p, visa_sponsorship: e.target.checked }))}
              />
              Boost Visa Sponsorship & Relocation Roles
            </label>
          </div>

          <div className="grid grid-cols-3 gap-2">
            {(['remote', 'hybrid', 'onsite'] as WorkMode[]).map((m) => (
              <button
                key={m}
                onClick={() => toggleWorkMode(m)}
                className={`py-1.5 rounded-xl text-xs font-bold capitalize border transition ${
                  preferences.work_modes.includes(m)
                    ? 'bg-indigo-600 text-white border-indigo-600'
                    : 'border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300'
                }`}
              >
                {m}
              </button>
            ))}
          </div>

          <div>
            <label className="block text-[11px] font-bold text-slate-500 mb-1">
              Active Discovery Channels ({preferences.sources.length} of {ALL_JOB_SOURCES.length})
            </label>
            <div className="flex flex-wrap gap-1 max-h-20 overflow-y-auto">
              {ALL_JOB_SOURCES.map((src) => {
                const active = preferences.sources.includes(src.id);
                return (
                  <button
                    key={src.id}
                    onClick={() => toggleSource(src.id)}
                    className={`px-2 py-0.5 rounded-md text-[10px] font-bold border transition ${
                      active
                        ? src.kind === 'Global'
                          ? 'bg-violet-600 text-white border-violet-600'
                          : src.kind === 'ATS'
                            ? 'bg-emerald-600 text-white border-emerald-600'
                            : 'bg-indigo-600 text-white border-indigo-600'
                        : 'border-slate-200 dark:border-slate-800 text-slate-500'
                    }`}
                  >
                    {src.label}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
