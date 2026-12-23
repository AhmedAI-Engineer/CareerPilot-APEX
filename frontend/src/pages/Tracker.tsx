import React, { useState } from 'react';
import { Calendar, Download, ExternalLink, FileSpreadsheet, KanbanSquare, MailCheck, Trash2 } from 'lucide-react';
import { api } from '../api';
import { useApp } from '../context/AppContext';
import type { ApplicationStatus } from '../types';

const COLUMNS: ApplicationStatus[] = ['Saved', 'Ready', 'Applied', 'Interview', 'Offer', 'Rejected'];

export const Tracker: React.FC = () => {
  const { applications, startExternalApply, refreshWorkspace, notify } = useApp();
  const [syncing, setSyncing] = useState(false);

  const moveCard = async (id: string, status: ApplicationStatus) => {
    try {
      await api.updateApplication(id, { status });
      await refreshWorkspace();
      notify(`Moved to ${status}`, 'info');
    } catch {
      notify('Could not update status', 'error');
    }
  };

  const handleSyncInbox = async () => {
    setSyncing(true);
    try {
      const res = await api.syncInboxConfirmations();
      await refreshWorkspace();
      notify(res.message, res.synced ? 'success' : 'info');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Inbox sync failed', 'error');
    } finally {
      setSyncing(false);
    }
  };

  const saveNotes = async (id: string, notes: string) => {
    try {
      await api.updateApplication(id, { notes });
      await refreshWorkspace();
    } catch {
      // ignore
    }
  };

  const removeCard = async (id: string) => {
    await api.deleteApplication(id);
    await refreshWorkspace();
  };

  const totalApplied = applications.filter((a) => ['Applied', 'Interview', 'Offer', 'Rejected'].includes(a.status)).length;
  const totalInterviews = applications.filter((a) => ['Interview', 'Offer'].includes(a.status)).length;
  const responseRate = totalApplied > 0 ? Math.round((totalInterviews / totalApplied) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold flex items-center gap-2">
            <KanbanSquare className="w-6 h-6 text-indigo-600" />
            Smart Job Tracker ({applications.length})
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Auto-tracks via Chrome Extension, Return Prompt, or 1-Click Gmail/Outlook Confirmation Sync.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            disabled={syncing}
            onClick={handleSyncInbox}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold shadow-sm disabled:opacity-60"
          >
            <MailCheck className="w-4 h-4" />
            {syncing ? 'Scanning Inbox...' : 'Sync Gmail/Outlook Confirmations'}
          </button>
          <a
            href={api.exportCsvUrl()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold"
          >
            <FileSpreadsheet className="w-4 h-4 text-emerald-600" /> Export CSV
          </a>
        </div>
      </div>

      {/* Funnel Conversion Summary Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-3.5">
          <div className="text-[11px] text-slate-500">Total Saved / Active</div>
          <div className="text-xl font-extrabold">{applications.length}</div>
        </div>
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-3.5">
          <div className="text-[11px] text-slate-500">Submitted (Applied)</div>
          <div className="text-xl font-extrabold text-indigo-600">{totalApplied}</div>
        </div>
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-3.5">
          <div className="text-[11px] text-slate-500">Interviews / Offers</div>
          <div className="text-xl font-extrabold text-emerald-600">{totalInterviews}</div>
        </div>
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-3.5">
          <div className="text-[11px] text-slate-500">Interview Conversion</div>
          <div className="text-xl font-extrabold text-violet-600">{responseRate}%</div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {COLUMNS.map((col) => {
          const cards = applications.filter((a) => a.status === col);
          return (
            <div key={col} className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-4 flex flex-col gap-3">
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2">
                <span className="font-bold text-sm">{col}</span>
                <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800">{cards.length}</span>
              </div>

              {!cards.length ? (
                <div className="text-xs text-slate-400 py-6 text-center">No jobs in {col}</div>
              ) : (
                cards.map((card) => (
                  <div key={card.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-semibold text-sm leading-snug">{card.job_title}</div>
                        <div className="text-xs text-slate-500">{card.company}{card.match_score > 0 ? ` • ${card.match_score}% match` : ''}</div>
                      </div>
                      <button onClick={() => removeCard(card.id)} className="text-slate-400 hover:text-red-500 p-1"><Trash2 className="w-3.5 h-3.5" /></button>
                    </div>

                    {card.follow_up_date && (
                      <div className="flex items-center gap-1 text-[11px] text-indigo-600 dark:text-indigo-400">
                        <Calendar className="w-3 h-3" /> Follow-up: {card.follow_up_date}
                      </div>
                    )}

                    <input
                      defaultValue={card.notes}
                      onBlur={(e) => { if (e.target.value !== card.notes) saveNotes(card.id, e.target.value); }}
                      placeholder="Add note (salary, recruiter name)..."
                      className="w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 py-1 text-[11px]"
                    />

                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      <select value={card.status} onChange={(e) => moveCard(card.id, e.target.value as ApplicationStatus)} className="text-[11px] rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 py-1">
                        {COLUMNS.map((s) => <option key={s} value={s}>Move to: {s}</option>)}
                      </select>
                      {card.tailored_cv_id && (
                        <a href={api.tailoredPdfUrl(card.tailored_cv_id)} className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-600 hover:underline">
                          <Download className="w-3 h-3" /> PDF
                        </a>
                      )}
                      {card.apply_url && (
                        <a
                          href={card.apply_url}
                          target="_blank"
                          rel="noreferrer"
                          onClick={() => startExternalApply({
                            job_id: card.job_id, job_title: card.job_title, company: card.company,
                            location: card.location, source: card.source, apply_url: card.apply_url,
                            contact_email: card.contact_email, match_score: card.match_score,
                          })}
                          className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-600 hover:underline ml-auto"
                        >
                          Apply <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
