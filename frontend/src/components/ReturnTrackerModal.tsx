import React from 'react';
import { CheckCircle2, Clock, X } from 'lucide-react';
import { useApp } from '../context/AppContext';

export const ReturnTrackerModal: React.FC = () => {
  const { pendingApply, returnPromptOpen, confirmExternalApply, dismissReturnPrompt } = useApp();

  if (!returnPromptOpen || !pendingApply) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
      <div className="w-full max-w-md bg-white dark:bg-slate-900 rounded-2xl border-2 border-emerald-500 shadow-2xl p-6 space-y-4">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <div className="h-10 w-10 rounded-xl bg-emerald-100 dark:bg-emerald-900/50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-bold text-base">Welcome Back! Did You Submit?</h3>
              <p className="text-xs text-slate-500">Auto-track your external company application</p>
            </div>
          </div>
          <button onClick={dismissReturnPrompt} className="p-1 text-slate-400 hover:text-slate-600"><X className="w-4 h-4" /></button>
        </div>

        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
          <div className="font-bold text-sm">{pendingApply.job_title}</div>
          <div className="text-xs text-slate-500">{pendingApply.company} • {pendingApply.location}</div>
        </div>

        <div className="flex flex-col sm:flex-row gap-2">
          <button
            onClick={confirmExternalApply}
            className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold flex items-center justify-center gap-1.5"
          >
            <CheckCircle2 className="w-4 h-4" /> Yes, Mark Applied (+6d Follow-Up)
          </button>
          <button
            onClick={dismissReturnPrompt}
            className="py-2.5 px-4 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold flex items-center justify-center gap-1"
          >
            <Clock className="w-3.5 h-3.5" /> Not Yet
          </button>
        </div>
      </div>
    </div>
  );
};
