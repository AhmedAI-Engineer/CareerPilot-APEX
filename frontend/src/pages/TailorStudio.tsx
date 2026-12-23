import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Award,
  Copy,
  Download,
  ExternalLink,
  FileCheck2,
  MailPlus,
  MessageSquareText,
  ScanSearch,
  Search,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { api } from '../api';
import { ScoreRing } from '../components/ScoreRing';
import { useApp } from '../context/AppContext';
import type { EmailSourceType, InterviewPrepPack, MockAnswerEvalResponse, PDFTemplateStyle } from '../types';

export const TailorStudio: React.FC = () => {
  const {
    profile,
    selectedMatch,
    activeTailoredCv,
    setActiveTailoredCv,
    setActiveTab,
    refreshWorkspace,
    notify,
  } = useApp();

  const [tone, setTone] = useState<'professional' | 'confident' | 'warm'>('professional');
  const [pdfTemplate, setPdfTemplate] = useState<PDFTemplateStyle>('modern');
  const [busy, setBusy] = useState(false);
  const [scanBusy, setScanBusy] = useState(false);
  const [emailTo, setEmailTo] = useState('');
  const [emailSource, setEmailSource] = useState<EmailSourceType>('none');
  const [emailSubject, setEmailSubject] = useState('');
  const [emailBody, setEmailBody] = useState('');
  const [prepPack, setPrepPack] = useState<InterviewPrepPack | null>(null);
  const [prepBusy, setPrepBusy] = useState(false);

  const [practiceIdx, setPracticeIdx] = useState<number>(0);
  const [practiceAnswer, setPracticeAnswer] = useState<string>('');
  const [evalResult, setEvalResult] = useState<MockAnswerEvalResponse | null>(null);
  const [evalBusy, setEvalBusy] = useState(false);

  useEffect(() => {
    if (selectedMatch && profile && (!activeTailoredCv || activeTailoredCv.job_id !== selectedMatch.job.id)) {
      runTailor();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedMatch?.job.id]);

  const runTailor = async () => {
    if (!profile || !selectedMatch) return;
    setBusy(true);
    setPrepPack(null);
    setEvalResult(null);
    try {
      const cv = await api.tailorCv(profile, selectedMatch.job, tone);
      setActiveTailoredCv(cv);
      setEmailTo(selectedMatch.job.contact_email || '');
      setEmailSource(selectedMatch.job.email_source || 'none');
      setEmailSubject(cv.outreach_email_subject);
      setEmailBody(cv.outreach_email_body);
      notify(
        `Tailored CV verified (${cv.verification_report.faithfulness_score}% faithful • ATS lifted to ${cv.ats_score}%)!`,
        'success'
      );
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Tailoring failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const copyText = async (txt: string, label: string) => {
    try {
      await navigator.clipboard.writeText(txt);
      notify(`Copied ${label} to clipboard!`, 'success');
    } catch {
      notify('Could not copy automatically — select text manually.', 'info');
    }
  };

  const handleScanPageEmail = async () => {
    if (!selectedMatch) return;
    setScanBusy(true);
    try {
      const res = await api.extractEmailFromPage(selectedMatch.job.apply_url, selectedMatch.job.company, selectedMatch.job.description);
      if (res.best_email) {
        setEmailTo(res.best_email);
        setEmailSource(res.email_source);
        notify(`Found public hiring email: ${res.best_email}`, 'success');
      } else {
        notify(res.note, 'info');
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Scan failed', 'error');
    } finally {
      setScanBusy(false);
    }
  };

  const handleQueueOutreach = async () => {
    if (!selectedMatch || !activeTailoredCv) return;
    try {
      await api.enqueueOutreach({
        job_id: selectedMatch.job.id,
        job_title: selectedMatch.job.title,
        company: selectedMatch.job.company,
        apply_url: selectedMatch.job.apply_url,
        recipient_email: emailTo,
        email_source: emailTo ? (emailSource === 'none' ? 'manual' : emailSource) : 'none',
        subject: emailSubject,
        body: emailBody,
        tailored_cv_id: activeTailoredCv.id,
      });
      await api.createApplication({
        job_id: selectedMatch.job.id,
        job_title: selectedMatch.job.title,
        company: selectedMatch.job.company,
        location: selectedMatch.job.location,
        source: selectedMatch.job.source,
        apply_url: selectedMatch.job.apply_url,
        contact_email: emailTo,
        status: 'Ready',
        match_score: selectedMatch.total_score,
        tailored_cv_id: activeTailoredCv.id,
      });
      await refreshWorkspace();
      notify('Added to Email Outreach Queue & Kanban CRM (Ready)!', 'success');
      setActiveTab('outreach');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Failed to queue outreach', 'error');
    } finally {
      // done
    }
  };

  const handleGenerateInterviewPrep = async () => {
    if (!profile || !selectedMatch) return;
    setPrepBusy(true);
    setEvalResult(null);
    try {
      const pack = await api.interviewPrep(profile, selectedMatch.job, selectedMatch.missing_skills);
      setPrepPack(pack);
      setPracticeIdx(0);
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Interview prep failed', 'error');
    } finally {
      setPrepBusy(false);
    }
  };

  const handleEvaluatePractice = async () => {
    if (!prepPack || !profile || !selectedMatch) return;
    if (practiceAnswer.trim().length < 15) {
      notify('Write a few sentences for your practice answer first.', 'error');
      return;
    }
    setEvalBusy(true);
    try {
      const q = prepPack.questions[practiceIdx]?.question || '';
      const res = await api.evaluateMockAnswer(q, practiceAnswer, selectedMatch.job.title, profile.skills);
      setEvalResult(res);
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Evaluation failed', 'error');
    } finally {
      setEvalBusy(false);
    }
  };

  if (!selectedMatch || !profile) {
    return (
      <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-dashed border-slate-300 dark:border-slate-700 p-12 text-center space-y-4">
        <FileCheck2 className="w-11 h-11 mx-auto text-indigo-400" />
        <h3 className="font-display font-bold text-lg">Choose a Role to Tailor Your CV & Practice Interviews</h3>
        <p className="text-xs sm:text-sm text-slate-500 max-w-md mx-auto">
          Select any job from <strong>2. Live Job Radar</strong> or paste any custom job description into <strong>3. Exact ATS Scanner</strong>.
        </p>
        <div className="flex justify-center gap-3">
          <button onClick={() => setActiveTab('matches')} className="px-4 py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-bold">
            Open Live Job Radar
          </button>
          <button onClick={() => setActiveTab('ats_scanner')} className="px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold">
            Paste Custom JD in ATS Scanner
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Target Header + Multi-Template PDF Exporter */}
      <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-4 bg-white dark:bg-[#0D1324] p-5 sm:p-6 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm">
        <div>
          <span className="text-[11px] font-extrabold text-indigo-600 dark:text-cyan-400 uppercase tracking-wider">
            Zero-Fabrication Tailoring Studio
          </span>
          <h2 className="font-display text-xl sm:text-2xl font-extrabold">
            {selectedMatch.job.title} — {selectedMatch.job.company}
          </h2>
          <p className="text-xs text-slate-500">
            {selectedMatch.job.location} {activeTailoredCv ? `• Powered by ${activeTailoredCv.llm_mode}` : ''}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={tone}
            onChange={(e) => setTone(e.target.value as 'professional' | 'confident' | 'warm')}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs font-bold"
          >
            <option value="professional">Tone: Executive Professional</option>
            <option value="confident">Tone: High-Impact Confident</option>
            <option value="warm">Tone: Collaborative Warm</option>
          </select>

          <select
            value={pdfTemplate}
            onChange={(e) => setPdfTemplate(e.target.value as PDFTemplateStyle)}
            className="rounded-xl border border-indigo-200 dark:border-indigo-800 bg-indigo-50/70 dark:bg-indigo-950/50 px-3 py-2 text-xs font-bold text-indigo-700 dark:text-cyan-300"
          >
            <option value="modern">PDF Style: Executive Modern</option>
            <option value="tech">PDF Style: Silicon Valley Tech</option>
            <option value="harvard">PDF Style: Classic Harvard ATS</option>
          </select>

          <button
            disabled={busy}
            onClick={runTailor}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition"
          >
            <Sparkles className="w-3.5 h-3.5" /> {busy ? 'Tailoring...' : 'Regenerate'}
          </button>

          {activeTailoredCv && (
            <a
              href={api.tailoredPdfUrl(activeTailoredCv.id, pdfTemplate)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-extrabold shadow-md shadow-emerald-600/20 transition"
            >
              <Download className="w-3.5 h-3.5" /> Export ATS PDF
            </a>
          )}
          <button
            onClick={() => setActiveTab('ats_scanner')}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold"
          >
            <ScanSearch className="w-3.5 h-3.5 text-cyan-500" /> Full ATS Matrix
          </button>
          {selectedMatch.job.apply_url && (
            <a
              href={selectedMatch.job.apply_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              Apply Link <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
        </div>
      </div>

      {activeTailoredCv && (
        <>
          {/* Before vs After ATS Score Delta + Zero-Fabrication Guardrail Banner */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-5 bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-4 flex items-center justify-around">
              <ScoreRing
                score={activeTailoredCv.base_ats_score ?? selectedMatch.total_score}
                size={84}
                label="Base CV"
              />
              <span className="text-lg font-extrabold text-slate-400">➔</span>
              <ScoreRing
                score={activeTailoredCv.ats_score}
                size={84}
                label="Tailored"
                delta={activeTailoredCv.ats_boost_delta ?? Math.max(0, activeTailoredCv.ats_score - (activeTailoredCv.base_ats_score ?? selectedMatch.total_score))}
              />
            </div>

            <div
              className={`lg:col-span-7 rounded-3xl p-5 border flex items-center justify-between gap-4 ${
                activeTailoredCv.verification_report.passed
                  ? 'bg-emerald-500/10 border-emerald-500/25'
                  : 'bg-amber-500/10 border-amber-500/25'
              }`}
            >
              <div className="flex items-start gap-3">
                {activeTailoredCv.verification_report.passed ? (
                  <ShieldCheck className="w-7 h-7 text-emerald-500 shrink-0 mt-0.5" />
                ) : (
                  <AlertTriangle className="w-7 h-7 text-amber-500 shrink-0 mt-0.5" />
                )}
                <div>
                  <div className="text-sm font-extrabold">
                    Zero-Fabrication Verifier: {activeTailoredCv.verification_report.faithfulness_score}% Grounded in Your Real CV
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">
                    {activeTailoredCv.verification_report.notes}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2.5">
                <h3 className="font-display font-bold text-base">Tailored Single-Column Resume Preview</h3>
                <span className="text-[11px] font-bold text-indigo-600 dark:text-cyan-400 uppercase">{pdfTemplate} style</span>
              </div>
              <div>
                <div className="text-xs font-bold uppercase text-slate-500 mb-1">Executive Summary</div>
                <p className="text-sm leading-relaxed">{activeTailoredCv.summary}</p>
              </div>
              <div>
                <div className="text-xs font-bold uppercase text-slate-500 mb-1.5">Prioritized Verified Skills</div>
                <div className="flex flex-wrap gap-1.5">
                  {activeTailoredCv.highlighted_skills.map((s) => (
                    <span
                      key={s}
                      className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-500/10 text-indigo-700 dark:text-cyan-300 border border-indigo-500/20"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <div className="text-xs font-bold uppercase text-slate-500 mb-2">Experience (Highest-Relevance Bullets First)</div>
                <div className="space-y-3.5">
                  {activeTailoredCv.tailored_experience.map((exp, idx) => (
                    <div key={idx} className="text-xs space-y-1">
                      <div className="font-bold text-sm">
                        {exp.role} {exp.company ? `— ${exp.company}` : ''}{' '}
                        {exp.duration && <span className="text-xs font-normal text-slate-400">({exp.duration})</span>}
                      </div>
                      <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                        {exp.highlights.map((h, hi) => (
                          <li key={hi}>{h}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="space-y-5">
              <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-3 shadow-sm">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-display font-bold text-base">Direct Hiring Manager Email</h3>
                  <button
                    disabled={scanBusy}
                    onClick={handleScanPageEmail}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl text-xs font-bold bg-indigo-500/10 text-indigo-700 dark:text-cyan-300"
                  >
                    <Search className="w-3.5 h-3.5" /> {scanBusy ? 'Scanning...' : 'Scan Job Page for Email'}
                  </button>
                </div>
                <input
                  value={emailTo}
                  onChange={(e) => {
                    setEmailTo(e.target.value);
                    setEmailSource('manual');
                  }}
                  placeholder="Recipient hiring email (click Scan Job Page or enter manually)"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs"
                />
                <input
                  value={emailSubject}
                  onChange={(e) => setEmailSubject(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs font-bold"
                />
                <textarea
                  rows={6}
                  value={emailBody}
                  onChange={(e) => setEmailBody(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs leading-relaxed"
                />
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={handleQueueOutreach}
                    className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold"
                  >
                    <MailPlus className="w-4 h-4" /> Queue Email & Attach PDF
                  </button>
                  <button
                    disabled={prepBusy}
                    onClick={handleGenerateInterviewPrep}
                    className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-bold"
                  >
                    <MessageSquareText className="w-4 h-4" /> {prepBusy ? 'Building Coach...' : 'Launch STAR Mock Interview Coach'}
                  </button>
                </div>
              </div>

              {activeTailoredCv.recruiter_dm && (
                <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5 space-y-2 shadow-sm">
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-sm">LinkedIn Recruiter / Hiring Manager DM</h3>
                    <button
                      onClick={() => copyText(activeTailoredCv.recruiter_dm, 'Recruiter DM')}
                      className="inline-flex items-center gap-1 text-xs font-bold text-indigo-600 dark:text-cyan-400 hover:underline"
                    >
                      <Copy className="w-3.5 h-3.5" /> Copy
                    </button>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{activeTailoredCv.recruiter_dm}</p>
                </div>
              )}

              <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-5 space-y-2 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-sm">Tailored Cover Letter</h3>
                  <button
                    onClick={() => copyText(activeTailoredCv.cover_letter, 'Cover Letter')}
                    className="inline-flex items-center gap-1 text-xs font-bold text-indigo-600 dark:text-cyan-400 hover:underline"
                  >
                    <Copy className="w-3.5 h-3.5" /> Copy
                  </button>
                </div>
                <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                  {activeTailoredCv.cover_letter}
                </pre>
              </div>
            </div>
          </div>

          {prepPack && (
            <div className="bg-white dark:bg-[#0D1324] rounded-3xl border-2 border-violet-500/40 p-6 space-y-5 shadow-md animate-fade-up">
              <div>
                <h3 className="font-display text-lg font-extrabold flex items-center gap-2 text-violet-600 dark:text-violet-400">
                  <Award className="w-5 h-5" /> Interactive STAR Mock Interview Coach — {prepPack.company}
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{prepPack.company_brief}</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {prepPack.questions.map((q, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      setPracticeIdx(idx);
                      setEvalResult(null);
                    }}
                    className={`text-left p-4 rounded-2xl border transition space-y-1.5 ${
                      practiceIdx === idx
                        ? 'bg-violet-500/10 border-violet-500'
                        : 'bg-slate-50 border-slate-200 dark:bg-slate-900/60 dark:border-slate-800'
                    }`}
                  >
                    <span className="text-[10px] font-extrabold uppercase text-violet-600 dark:text-violet-400">{q.category}</span>
                    <div className="text-sm font-bold">{q.question}</div>
                    <div className="text-xs text-emerald-700 dark:text-emerald-300">Tip: {q.coaching_tip}</div>
                  </button>
                ))}
              </div>

              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/60 space-y-3">
                <div className="text-xs font-bold">
                  Practice Question #{practiceIdx + 1}: {prepPack.questions[practiceIdx]?.question}
                </div>
                <textarea
                  rows={4}
                  value={practiceAnswer}
                  onChange={(e) => setPracticeAnswer(e.target.value)}
                  placeholder="Write your spoken answer using Situation, Task, Action, and measurable Result..."
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3.5 py-2.5 text-sm"
                />
                <button
                  disabled={evalBusy}
                  onClick={handleEvaluatePractice}
                  className="px-4 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-bold"
                >
                  {evalBusy ? 'Scoring Answer...' : 'Score My Practice Answer (STAR Method)'}
                </button>

                {evalResult && (
                  <div className="p-4 rounded-2xl bg-white dark:bg-[#0D1324] border border-slate-200 dark:border-slate-800 space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-bold text-sm">{evalResult.verdict}</span>
                      <span className="px-3 py-1 rounded-full text-xs font-extrabold bg-indigo-500/15 text-indigo-700 dark:text-cyan-300">
                        Score: {evalResult.score} / 100
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-2 text-xs">
                      {Object.entries(evalResult.star_checklist).map(([k, ok]) => (
                        <span
                          key={k}
                          className={`px-2.5 py-0.5 rounded-full font-bold ${
                            ok
                              ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                              : 'bg-slate-100 text-slate-500 dark:bg-slate-800'
                          }`}
                        >
                          {ok ? '✓' : '○'} {k}
                        </span>
                      ))}
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                      <div>
                        <div className="font-bold text-emerald-600 mb-1">Strengths</div>
                        <ul className="list-disc pl-4 space-y-0.5">
                          {evalResult.strengths.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <div className="font-bold text-amber-600 mb-1">Improvements</div>
                        <ul className="list-disc pl-4 space-y-0.5">
                          {evalResult.improvements.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
