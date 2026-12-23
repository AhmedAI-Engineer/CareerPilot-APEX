import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  FileCheck2,
  Layers,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Wand2,
  XCircle,
} from 'lucide-react';
import { api } from '../api';
import { ScoreRing } from '../components/ScoreRing';
import { useApp } from '../context/AppContext';
import type { BulletRewriteResponse, JobListing } from '../types';

const SAMPLE_JDS = [
  {
    label: 'AI / LLM & Vision Engineer',
    title: 'AI / Machine Learning Engineer',
    company: 'Core42 / Anthropic Partner',
    jd: `We are seeking an AI / Machine Learning Engineer (1-3 years experience) to build production RAG, Agentic AI workflows, and Computer Vision microservices.
Requirements:
- Strong hands-on proficiency in Python, PyTorch, LangGraph, LangChain, RAG, LLMs, and OpenCV / YOLO.
- Experience deploying scalable APIs with FastAPI, Docker, PostgreSQL (pgvector), and CI/CD via GitHub Actions.
- Bonus: Kubernetes, ONNX runtime optimization, and MLOps experiment tracking with MLflow.
- Cross-functional collaboration, analytical problem-solving, and agile delivery mindset.`,
  },
  {
    label: 'ICU Registered Nurse',
    title: 'Critical Care Registered Nurse (ICU)',
    company: 'Cleveland Clinic',
    jd: `Hiring a Registered Nurse with 2-5 years of ICU and Emergency Care experience.
Requirements:
- Active Nursing License, BLS, ACLS, and PALS certification.
- Proven expertise in Patient Care, Clinical Assessment, Triage, Telemetry, IV Therapy, Medication Administration, and Epic Electronic Health Records (EHR).
- Strict adherence to HIPAA and Infection Control protocols with multidisciplinary collaboration.`,
  },
  {
    label: 'FP&A Financial Analyst',
    title: 'Corporate FP&A Financial Analyst',
    company: 'Revolut / Majid Al Futtaim',
    jd: `Looking for a Financial Analyst with 2-4 years experience in FP&A, Financial Modeling, Budgeting, and Forecasting.
Requirements:
- Advanced Excel, SQL, Power BI executive KPI dashboards, and Variance Analysis.
- Solid grounding in IFRS / GAAP reporting, DCF Valuation, and ERP / SAP workflows.
- Strong executive communication and stakeholder reporting.`,
  },
];

export const ATSScanner: React.FC = () => {
  const {
    profile,
    setProfile,
    selectedMatch,
    setSelectedMatch,
    setActiveTailoredCv,
    activeAtsReport: report,
    setActiveAtsReport: setReport,
    setActiveTab,
    notify,
  } = useApp();

  const [jobTitle, setJobTitle] = useState(selectedMatch?.job.title || '');
  const [company, setCompany] = useState(selectedMatch?.job.company || '');
  const [jdText, setJdText] = useState(selectedMatch?.job.description || '');
  const [kwFilter, setKwFilter] = useState<'all' | 'exact' | 'synonym' | 'missing'>('all');
  const [busy, setBusy] = useState(false);

  // Bullet Rewriter state
  const [bulletInput, setBulletInput] = useState('');
  const [bulletRes, setBulletRes] = useState<BulletRewriteResponse | null>(null);
  const [bulletBusy, setBulletBusy] = useState(false);

  useEffect(() => {
    if (selectedMatch) {
      setJobTitle(selectedMatch.job.title);
      setCompany(selectedMatch.job.company);
      setJdText(selectedMatch.job.description);
    }
  }, [selectedMatch]);

  useEffect(() => {
    if (profile && profile.experience?.[0]?.highlights?.[0] && !bulletInput) {
      setBulletInput(profile.experience[0].highlights[0]);
    }
  }, [profile, bulletInput]);

  const handleLoadSampleProfileAndJd = async (idx: number) => {
    const sample = SAMPLE_JDS[idx];
    setJobTitle(sample.title);
    setCompany(sample.company);
    setJdText(sample.jd);
    let activeProf = profile;
    if (!activeProf) {
      const sampleKey = idx === 1 ? 'registered_nurse' : idx === 2 ? 'financial_analyst' : 'ai_engineer';
      activeProf = await api.loadSample(sampleKey);
      setProfile(activeProf);
    }
    if (activeProf) {
      setBusy(true);
      try {
        const res = await api.exactAtsScan(activeProf, sample.title, sample.company, sample.jd);
        setReport(res);
        notify(`Exact 6-Vendor ATS Simulation complete: ${res.overall_match_score}% (${res.match_grade})!`, 'success');
      } catch (err) {
        notify(err instanceof Error ? err.message : 'ATS scan failed', 'error');
      } finally {
        setBusy(false);
      }
    }
  };

  const handleRunScan = async () => {
    if (!profile) {
      notify('Add or select a sample CV in Step 1 first (or click a 1-Click Sample JD above)!', 'error');
      return;
    }
    if (jdText.trim().length < 25) {
      notify('Paste a target job description (at least 25 characters) to run the exact ATS scan.', 'error');
      return;
    }
    setBusy(true);
    try {
      const res = await api.exactAtsScan(
        profile,
        jobTitle.trim() || 'Target Role',
        company.trim() || 'Target Employer',
        jdText.trim()
      );
      setReport(res);
      notify(`Exact ATS Match: ${res.overall_match_score}% → Projected Tailored Score: ${res.projected_tailored_score}%!`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'ATS scan failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleRewriteBullet = async () => {
    if (!profile || bulletInput.trim().length < 6) return notify('Enter a bullet point to enhance.', 'error');
    setBulletBusy(true);
    try {
      const kws = report ? report.keyword_matrix.filter((k) => k.status !== 'missing').map((k) => k.keyword) : profile.skills;
      const res = await api.rewriteBullet(profile, bulletInput, jobTitle || profile.headline, kws);
      setBulletRes(res);
      notify(`Enhanced bullet using ${res.llm_mode}!`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Bullet enhancement failed', 'error');
    } finally {
      setBulletBusy(false);
    }
  };

  const handleJumpToTailor = () => {
    if (!profile || !jdText.trim()) return;
    const syntheticJob: JobListing = selectedMatch?.job && selectedMatch.job.description === jdText
      ? selectedMatch.job
      : {
          id: `custom_${Date.now().toString(36)}`,
          title: jobTitle.trim() || 'Target Role',
          company: company.trim() || 'Target Company',
          location: profile.location || 'Remote / Global',
          country: 'Remote / Global',
          work_mode: 'remote',
          salary_text: '',
          source: 'ats_scanner',
          source_attribution: '',
          apply_url: '',
          contact_email: '',
          email_source: 'none',
          verification_tier: 'direct_website',
          verification_label: 'Custom ATS Scan Target',
          ats_platform: 'Enterprise ATS',
          ats_tip: 'Single-column ATS PDF recommended.',
          posted_at: new Date().toISOString().slice(0, 10),
          description: jdText,
          tags: report ? report.keyword_matrix.slice(0, 8).map((k) => k.keyword) : [],
          profession_domain: profile.profession_domain,
          visa_sponsorship: false,
          seniority_tier: 'unspecified',
          scam_risk_score: 0,
          scam_flags: [],
        };

    setSelectedMatch({
      job: syntheticJob,
      total_score: report?.overall_match_score ?? 82,
      skill_score: report?.hard_skills_score ?? 82,
      experience_score: report?.experience_alignment_score ?? 88,
      title_score: report?.title_alignment_score ?? 85,
      semantic_score: 84,
      hard_skills_score: report?.hard_skills_score,
      soft_skills_score: report?.soft_skills_score,
      ats_parseability_score: report?.parseability_score,
      impact_metrics_score: report?.impact_metrics_score,
      match_grade: report?.match_grade,
      experience_fit_label: 'Verified via Exact ATS Scanner',
      matched_skills: report ? report.keyword_matrix.filter((k) => k.status !== 'missing').map((k) => k.keyword) : [],
      missing_skills: report ? report.keyword_matrix.filter((k) => k.status === 'missing').map((k) => k.keyword) : [],
      reasons: report?.top_fixes || [],
      skill_gap_roadmap: [],
    });
    setActiveTailoredCv(null);
    setActiveTab('tailor');
  };

  const filteredMatrix = (report?.keyword_matrix || []).filter((r) => kwFilter === 'all' || r.status === kwFilter);

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="rounded-3xl bg-gradient-to-br from-indigo-950 via-[#0F172A] to-violet-950 text-white p-6 sm:p-8 border border-indigo-500/30 shadow-xl relative overflow-hidden">
        <div className="pointer-events-none absolute -right-16 -top-16 w-64 h-64 rounded-full bg-cyan-500/15 blur-3xl" />
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-5 relative z-10">
          <div className="space-y-2 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-cyan-500/15 border border-cyan-400/30 text-cyan-300 text-xs font-extrabold uppercase tracking-wider">
              <ScanSearch className="w-3.5 h-3.5" /> Jobscan + Rezi + Resume Worded Parity Engine
            </span>
            <h2 className="font-display text-2xl sm:text-3xl font-extrabold tracking-tight">
              Exact 6-Vendor ATS Simulator & Keyword Frequency Matrix
            </h2>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
              Paste <strong>any job description</strong> from LinkedIn, Workday, Greenhouse, or an employer site to see your exact Hard/Soft Skill match, literal vs. synonym frequency counts, and how 6 major corporate ATS parsers score your CV.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {SAMPLE_JDS.map((s, i) => (
              <button
                key={s.label}
                disabled={busy}
                onClick={() => handleLoadSampleProfileAndJd(i)}
                className="px-3 py-2 rounded-xl bg-white/10 hover:bg-white/20 border border-white/15 text-xs font-bold transition"
              >
                Try: {s.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Input Card */}
      <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 mb-1">Target Role Title</label>
            <input
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              placeholder="e.g. Senior AI Engineer, ICU Nurse, FP&A Analyst"
              className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm font-medium"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 mb-1">Target Company</label>
            <input
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="e.g. Careem, Stripe, Revolut, Siemens"
              className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm font-medium"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-500 dark:text-slate-400 mb-1">
            Full Job Description (Paste directly from LinkedIn, Indeed, Workday, Greenhouse, etc.)
          </label>
          <textarea
            rows={5}
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            placeholder="Paste the complete job requirements, responsibilities, and qualifications here..."
            className="w-full rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-4 py-3 text-xs sm:text-sm leading-relaxed"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="text-xs text-slate-500 dark:text-slate-400">
            Active CV:{' '}
            {profile ? (
              <strong className="text-indigo-600 dark:text-cyan-400">
                {profile.full_name} ({profile.skills.length} skills • {profile.years_experience} yr exp)
              </strong>
            ) : (
              <span className="text-amber-500 font-semibold">No CV loaded yet — click any "Try:" button above or upload in Step 1</span>
            )}
          </div>
          <div className="flex flex-wrap gap-2.5">
            <button
              disabled={busy}
              onClick={handleRunScan}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-xs sm:text-sm font-extrabold shadow-lg shadow-indigo-600/25 transition disabled:opacity-60"
            >
              <ScanSearch className="w-4 h-4" />
              {busy ? 'Simulating 6 Enterprise ATS Engines...' : 'Run Exact ATS Diagnostic Scan'}
            </button>
            {report && (
              <button
                onClick={handleJumpToTailor}
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs sm:text-sm font-extrabold shadow-lg shadow-emerald-600/20 transition"
              >
                <FileCheck2 className="w-4 h-4" />
                Auto-Tailor My CV to {report.projected_tailored_score}% <ArrowRight className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Diagnostic Report Results */}
      {report && (
        <div className="space-y-6 animate-fade-up">
          {/* Top Executive Score Card */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5 bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 flex flex-col justify-between gap-5 shadow-sm">
              <div className="flex items-center justify-around gap-4">
                <ScoreRing score={report.overall_match_score} size={112} strokeWidth={9} label="Current CV" sublabel={report.match_grade} />
                <div className="text-slate-400 font-extrabold text-xl">➔</div>
                <ScoreRing
                  score={report.projected_tailored_score}
                  size={112}
                  strokeWidth={9}
                  label="Tailored CV"
                  delta={Math.max(0, report.projected_tailored_score - report.overall_match_score)}
                />
              </div>

              <div className="p-4 rounded-2xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200/80 dark:border-indigo-800/60 text-xs leading-relaxed text-slate-700 dark:text-slate-200">
                <div className="font-bold text-indigo-700 dark:text-cyan-300 mb-1 flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" /> Executive ATS Verdict
                </div>
                {report.executive_verdict}
              </div>

              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
                  <div className="text-lg font-extrabold text-emerald-600 dark:text-emerald-400">{report.exact_matched_count}</div>
                  <div className="text-[10px] font-bold text-slate-500">Exact Matches</div>
                </div>
                <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/20">
                  <div className="text-lg font-extrabold text-cyan-600 dark:text-cyan-400">{report.synonym_matched_count}</div>
                  <div className="text-[10px] font-bold text-slate-500">Synonym Matches</div>
                </div>
                <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20">
                  <div className="text-lg font-extrabold text-amber-600 dark:text-amber-400">{report.missing_count}</div>
                  <div className="text-[10px] font-bold text-slate-500">Missing Gaps</div>
                </div>
              </div>
            </div>

            {/* 6-Dimension Sub-Score Breakdown + Actionable Fixes */}
            <div className="lg:col-span-7 bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-5 shadow-sm">
              <h3 className="font-display font-bold text-base flex items-center gap-2">
                <Layers className="w-5 h-5 text-indigo-500" /> 6-Dimension Exact Match Breakdown
              </h3>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[
                  { label: 'Hard Skills & Domain Stack (40% wt)', val: report.hard_skills_score, color: 'from-indigo-500 to-cyan-400' },
                  { label: 'Experience & Seniority Fit (18% wt)', val: report.experience_alignment_score, color: 'from-emerald-500 to-teal-400' },
                  { label: 'Role Title Alignment (14% wt)', val: report.title_alignment_score, color: 'from-violet-500 to-fuchsia-400' },
                  { label: 'ATS Formatting & Parseability (12% wt)', val: report.parseability_score, color: 'from-cyan-500 to-blue-500' },
                  { label: 'Quantified Impact & Verbs (10% wt)', val: report.impact_metrics_score, color: 'from-amber-500 to-orange-400' },
                  { label: 'Soft Skills & Leadership (6% wt)', val: report.soft_skills_score, color: 'from-pink-500 to-rose-400' },
                ].map((bar) => (
                  <div key={bar.label} className="space-y-1.5">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-slate-600 dark:text-slate-300">{bar.label}</span>
                      <span className="font-mono text-slate-900 dark:text-white">{bar.val}%</span>
                    </div>
                    <div className="h-2.5 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full rounded-full bg-gradient-to-r ${bar.color} transition-all duration-700`}
                        style={{ width: `${Math.min(100, Math.max(8, bar.val))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="pt-2 border-t border-slate-100 dark:border-slate-800 space-y-2">
                <div className="text-xs font-extrabold uppercase tracking-wider text-indigo-600 dark:text-cyan-400">
                  Highest-ROI Actions to Beat 90%+
                </div>
                <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
                  {report.top_fixes.map((fix, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                      <span>{fix}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* 6-Vendor Enterprise ATS Parser Compatibility Simulator */}
          <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-sm">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h3 className="font-display font-bold text-base flex items-center gap-2">
                  <Cpu className="w-5 h-5 text-violet-500" /> 6-Vendor Enterprise ATS Parser Simulation
                </h3>
                <p className="text-xs text-slate-500">
                  How Fortune 500 & Unicorn ATS platforms parse and rank your current resume against this JD.
                </p>
              </div>
              <span className="text-[11px] font-bold text-emerald-600 dark:text-emerald-400 inline-flex items-center gap-1">
                <ShieldCheck className="w-4 h-4" /> Single-Column PDF Export Solves Layout Risks
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3.5">
              {report.ats_simulations.map((sim) => {
                const badgeCls =
                  sim.status === 'Pass'
                    ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'
                    : sim.status === 'Warning'
                      ? 'bg-amber-500/15 text-amber-600 dark:text-amber-300 border-amber-500/30'
                      : 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border-indigo-500/30';
                return (
                  <div
                    key={sim.platform}
                    className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-bold text-sm">{sim.platform}</div>
                        <div className="text-[10px] text-slate-500">{sim.vendor_share}</div>
                      </div>
                      <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-extrabold border ${badgeCls}`}>
                        {sim.compatibility_score}% • {sim.status}
                      </span>
                    </div>
                    <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{sim.note}</p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Interactive Keyword Frequency Matrix Table */}
          <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-sm">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h3 className="font-display font-bold text-base">Exact Keyword Frequency & Synonym Matrix</h3>
                <p className="text-xs text-slate-500">
                  Direct side-by-side comparison of keyword frequency in the Job Description vs. your Resume.
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: 'all', label: `All (${report.keyword_matrix.length})` },
                  { id: 'exact', label: `✓ Exact (${report.exact_matched_count})` },
                  { id: 'synonym', label: `≈ Synonym (${report.synonym_matched_count})` },
                  { id: 'missing', label: `✗ Missing (${report.missing_count})` },
                ].map((f) => (
                  <button
                    key={f.id}
                    onClick={() => setKwFilter(f.id as typeof kwFilter)}
                    className={`px-3 py-1 rounded-xl text-xs font-bold transition ${
                      kwFilter === f.id
                        ? 'bg-indigo-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 uppercase text-[10px]">
                    <th className="py-2.5 pr-3">Keyword / Competency</th>
                    <th className="py-2.5 px-3">Category</th>
                    <th className="py-2.5 px-3">Priority</th>
                    <th className="py-2.5 px-3 text-center">JD Count</th>
                    <th className="py-2.5 px-3 text-center">Your CV</th>
                    <th className="py-2.5 pl-3">ATS Match Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {filteredMatrix.map((row) => (
                    <tr key={`${row.keyword}-${row.category}`} className="hover:bg-slate-50/80 dark:hover:bg-slate-900/40">
                      <td className="py-2.5 pr-3 font-bold text-slate-900 dark:text-white">{row.keyword}</td>
                      <td className="py-2.5 px-3 text-slate-500">{row.category}</td>
                      <td className="py-2.5 px-3">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            row.importance === 'Critical'
                              ? 'bg-rose-500/15 text-rose-600 dark:text-rose-300'
                              : row.importance === 'High'
                                ? 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-300'
                                : 'bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                          }`}
                        >
                          {row.importance}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-center font-mono font-bold">{row.jd_mentions}×</td>
                      <td className="py-2.5 px-3 text-center font-mono font-bold">{row.cv_mentions}×</td>
                      <td className="py-2.5 pl-3">
                        {row.status === 'exact' ? (
                          <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-bold">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Exact Match
                          </span>
                        ) : row.status === 'synonym' ? (
                          <span className="inline-flex items-center gap-1 text-cyan-600 dark:text-cyan-400 font-bold">
                            <AlertCircle className="w-3.5 h-3.5" /> {row.matched_via}
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-amber-600 dark:text-amber-400 font-bold">
                            <XCircle className="w-3.5 h-3.5" /> Missing from CV
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Formatting Checks + 1-Click Ethical Bullet Enhancer */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-3 shadow-sm">
              <h3 className="font-display font-bold text-base">Structural & Formatting Audit</h3>
              <div className="space-y-2.5">
                {report.formatting_checks.map((chk) => (
                  <div
                    key={chk.check_name}
                    className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-800 flex items-start gap-2.5 text-xs"
                  >
                    {chk.passed ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    ) : (
                      <AlertCircle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                    )}
                    <div>
                      <div className="font-bold">{chk.check_name}</div>
                      <div className="text-slate-500 dark:text-slate-400 mt-0.5">{chk.detail}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-sm">
              <div>
                <h3 className="font-display font-bold text-base flex items-center gap-2">
                  <Wand2 className="w-5 h-5 text-indigo-500" /> 1-Click AI Bullet Quantifier & Rewriter
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Upgrades weak passive bullets into executive STAR/XYZ statements using ONLY your verified CV skills.
                </p>
              </div>
              <textarea
                rows={3}
                value={bulletInput}
                onChange={(e) => setBulletInput(e.target.value)}
                placeholder="Paste any experience bullet point (e.g. 'Worked on backend APIs and helped deploy models')..."
                className="w-full rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-xs leading-relaxed"
              />
              <button
                disabled={bulletBusy}
                onClick={handleRewriteBullet}
                className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold inline-flex items-center gap-1.5 transition"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {bulletBusy ? 'Enhancing Bullet...' : 'Upgrade Bullet Impact'}
              </button>

              {bulletRes && (
                <div className="p-4 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-extrabold text-emerald-700 dark:text-emerald-300">
                      Upgraded Executive Bullet ({bulletRes.llm_mode})
                    </span>
                    <button
                      onClick={() => {
                        navigator.clipboard.writeText(bulletRes.rewritten);
                        notify('Copied upgraded bullet!', 'success');
                      }}
                      className="text-indigo-600 dark:text-cyan-300 font-bold hover:underline"
                    >
                      Copy
                    </button>
                  </div>
                  <p className="font-medium text-slate-800 dark:text-slate-100 leading-relaxed">• {bulletRes.rewritten}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
