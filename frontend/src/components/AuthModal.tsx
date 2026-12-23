import React, { useState } from 'react';
import { Lock, ShieldCheck, X } from 'lucide-react';
import { api } from '../api';
import { useApp } from '../context/AppContext';

export const AuthModal: React.FC = () => {
  const { authModalOpen, setAuthModalOpen, handleAuthSuccess, user, notify } = useApp();
  const [mode, setMode] = useState<'register' | 'login'>('register');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);

  if (!authModalOpen) return null;

  const submit = async (e: React.FormEvent) => {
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

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
      <div className="w-full max-w-md bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-2xl p-6 space-y-5">
        <div className="flex items-start justify-between">
          <div>
            <span className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 dark:text-indigo-400">
              <ShieldCheck className="w-3.5 h-3.5" /> CareerPilot SaaS Account
            </span>
            <h3 className="text-xl font-bold mt-0.5">{mode === 'register' ? 'Save Your Free Account' : 'Sign In'}</h3>
            <p className="text-xs text-slate-500 mt-1">
              {mode === 'register' && user?.is_guest
                ? 'Your uploaded CV, saved jobs, and tailored PDFs will automatically move into your account.'
                : 'Access your private job workspace and subscription plan from anywhere.'}
            </p>
          </div>
          <button onClick={() => setAuthModalOpen(false)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold">
          <button type="button" onClick={() => setMode('register')} className={`py-2 rounded-lg transition ${mode === 'register' ? 'bg-white dark:bg-slate-900 shadow-sm' : 'text-slate-500'}`}>
            Create Account
          </button>
          <button type="button" onClick={() => setMode('login')} className={`py-2 rounded-lg transition ${mode === 'login' ? 'bg-white dark:bg-slate-900 shadow-sm' : 'text-slate-500'}`}>
            Sign In
          </button>
        </div>

        <form onSubmit={submit} className="space-y-3">
          {mode === 'register' && (
            <input required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name" className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm" />
          )}
          <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email Address" className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm" />
          <input required type="password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password (min 6 chars)" className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm" />
          <button disabled={busy} type="submit" className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold flex items-center justify-center gap-2 disabled:opacity-60">
            <Lock className="w-4 h-4" /> {busy ? 'Please wait...' : mode === 'register' ? 'Create Account' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
};
