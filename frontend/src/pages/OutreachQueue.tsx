import React, { useEffect, useState } from 'react';
import {
  CheckCheck,
  CheckCircle2,
  Download,
  ExternalLink,
  KeyRound,
  Mail,
  Search,
  Send,
  Shield,
  Trash2,
  Unplug,
} from 'lucide-react';
import { api } from '../api';
import { useApp } from '../context/AppContext';
import type { OutreachItem } from '../types';

const SMTP_PRESETS = {
  gmail: { host: 'smtp.gmail.com', port: 587 },
  outlook: { host: 'smtp.office365.com', port: 587 },
  yahoo: { host: 'smtp.mail.yahoo.com', port: 587 },
  custom: { host: '', port: 587 },
};

export const OutreachQueue: React.FC = () => {
  const { outreachQueue, emailStatus, profile, refreshWorkspace, notify } = useApp();

  const [provider, setProvider] = useState<'gmail' | 'outlook' | 'yahoo' | 'custom'>('gmail');
  const [smtpHost, setSmtpHost] = useState('smtp.gmail.com');
  const [smtpPort, setSmtpPort] = useState(587);
  const [emailAddress, setEmailAddress] = useState('');
  const [appPassword, setAppPassword] = useState('');
  const [fromName, setFromName] = useState('');
  const [dailyLimit, setDailyLimit] = useState(25);
  const [delaySeconds, setDelaySeconds] = useState(4);
  const [showEmailSetup, setShowEmailSetup] = useState(true);
  const [testingEmail, setTestingEmail] = useState(false);

  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [dryRun, setDryRun] = useState<boolean>(true);
  const [busy, setBusy] = useState(false);
  const [scanningId, setScanningId] = useState<string | null>(null);

  useEffect(() => {
    if (emailStatus?.connected) {
      setProvider(emailStatus.provider);
      setSmtpHost(emailStatus.smtp_host);
      setSmtpPort(emailStatus.smtp_port);
      setEmailAddress(emailStatus.email_address);
      setFromName(emailStatus.from_name || profile?.full_name || '');
      setDailyLimit(emailStatus.daily_limit);
      setDelaySeconds(emailStatus.delay_seconds);
      setShowEmailSetup(false);
      setDryRun(false);
    } else if (profile?.email && !emailAddress) {
      setEmailAddress(profile.email);
      setFromName(profile.full_name || '');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [emailStatus?.connected, profile?.email]);

  const handleProviderChange = (p: 'gmail' | 'outlook' | 'yahoo' | 'custom') => {
    setProvider(p);
    if (p !== 'custom') {
      setSmtpHost(SMTP_PRESETS[p].host);
      setSmtpPort(SMTP_PRESETS[p].port);
    }
  };

  const handleConnectEmail = async () => {
    if (!emailAddress.trim() || (!appPassword.trim() && !emailStatus?.has_password)) {
      notify('Enter your personal email address and 16-character App Password.', 'error');
      return;
    }
    setTestingEmail(true);
    try {
      const res = await api.testAndSaveEmailConfig({
        provider,
        smtp_host: smtpHost,
        smtp_port: smtpPort,
        email_address: emailAddress.trim(),
        app_password: appPassword.trim(),
        from_name: fromName.trim() || profile?.full_name || 'Applicant',
        daily_limit: dailyLimit,
        delay_seconds: delaySeconds,
      });
      if (res.verified) {
        notify(res.message, 'success');
        setAppPassword('');
        setShowEmailSetup(false);
        setDryRun(false);
        await refreshWorkspace();
      } else {
        notify(res.message, 'error');
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : 'SMTP test failed', 'error');
    } finally {
      setTestingEmail(false);
    }
  };

  const handleDisconnect = async () => {
    await api.disconnectEmail();
    await refreshWorkspace();
    setShowEmailSetup(true);
    setDryRun(true);
    notify('Email account disconnected from your workspace.', 'info');
  };

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const selectAllReadyWithEmail = () => {
    setSelectedIds(
      outreachQueue
        .filter((i) => (i.status === 'Draft' || i.status === 'Approved') && i.recipient_email.includes('@'))
        .map((i) => i.id)
    );
  };

  const handleUpdateEmail = async (item: OutreachItem, newEmail: string) => {
    try {
      await api.updateOutreach(item.id, { recipient_email: newEmail, email_source: 'manual' });
      await refreshWorkspace();
    } catch {
      notify('Could not save recipient email', 'error');
    }
  };

  const handleScanRowEmail = async (item: OutreachItem) => {
    if (!item.apply_url) return notify('No job URL saved — enter a recruiter email manually.', 'info');
    setScanningId(item.id);
    try {
      const res = await api.extractEmailFromPage(item.apply_url, item.company, '');
      if (res.best_email) {
        await api.updateOutreach(item.id, { recipient_email: res.best_email, email_source: res.email_source });
        await refreshWorkspace();
        notify(`Extracted ${res.best_email} for ${item.company}!`, 'success');
      } else {
        notify(res.note, 'info');
      }
    } catch {
      notify('Could not scan page — use Apply Directly or enter email manually.', 'info');
    } finally {
      setScanningId(null);
    }
  };

  const handleApproveAndSend = async () => {
    if (!selectedIds.length) return notify('Check at least one company with a valid recipient email.', 'error');
    setBusy(true);
    try {
      await api.approveOutreach(selectedIds);
      const res = await api.sendOutreach(selectedIds, dryRun);
      await refreshWorkspace();
      setSelectedIds([]);
      notify(
        `Processed ${res.processed_count} application email(s) with tailored PDF CVs` +
          (res.warnings.length ? ` — Note: ${res.warnings[0]}` : ''),
        res.processed_count > 0 ? 'success' : 'info'
      );
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Batch dispatch failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id: string) => {
    await api.deleteOutreach(id);
    await refreshWorkspace();
  };

  return (
    <div className="space-y-6">
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-indigo-100 dark:bg-indigo-900/50 text-indigo-600 dark:text-indigo-300 flex items-center justify-center">
              <KeyRound className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base">Connect Your Personal Email Account</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Attach your own Gmail or Outlook so applications go straight from you with tailored PDF resumes attached.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {emailStatus?.connected ? (
              <>
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                  <CheckCircle2 className="w-4 h-4" /> Connected: {emailStatus.email_address}
                </span>
                <button onClick={() => setShowEmailSetup((s) => !s)} className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold">
                  {showEmailSetup ? 'Hide' : 'Settings'}
                </button>
                <button onClick={handleDisconnect} className="p-2 rounded-xl border border-red-200 dark:border-red-800 text-red-600" title="Disconnect">
                  <Unplug className="w-4 h-4" />
                </button>
              </>
            ) : (
              <button onClick={() => setShowEmailSetup((s) => !s)} className="px-3.5 py-1.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold">
                {showEmailSetup ? 'Hide Setup' : 'Connect Gmail / Outlook'}
              </button>
            )}
          </div>
        </div>

        {showEmailSetup && (
          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 mb-1">Provider</label>
                <select value={provider} onChange={(e) => handleProviderChange(e.target.value as 'gmail' | 'outlook' | 'yahoo' | 'custom')} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs font-medium">
                  <option value="gmail">Gmail (Recommended)</option>
                  <option value="outlook">Outlook / Office 365</option>
                  <option value="yahoo">Yahoo Mail</option>
                  <option value="custom">Custom SMTP</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 mb-1">Your Name</label>
                <input value={fromName} onChange={(e) => setFromName(e.target.value)} placeholder="Your Full Name" className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 mb-1">Personal Email</label>
                <input type="email" value={emailAddress} onChange={(e) => setEmailAddress(e.target.value)} placeholder="you@gmail.com" className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-500 mb-1">16-Char App Password</label>
                <input type="password" value={appPassword} onChange={(e) => setAppPassword(e.target.value)} placeholder={emailStatus?.has_password ? '•••••••••••• (saved)' : 'xxxx xxxx xxxx xxxx'} className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
            </div>

            {provider === 'custom' && (
              <div className="grid grid-cols-2 gap-3 max-w-md">
                <input value={smtpHost} onChange={(e) => setSmtpHost(e.target.value)} placeholder="SMTP Host" className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
                <input type="number" value={smtpPort} onChange={(e) => setSmtpPort(Number(e.target.value) || 587)} placeholder="Port (587)" className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex flex-wrap items-center gap-4 text-xs">
                <label className="flex items-center gap-1.5">
                  <span className="text-slate-500">Daily Cap:</span>
                  <input type="number" min={1} max={50} value={dailyLimit} onChange={(e) => setDailyLimit(Number(e.target.value) || 25)} className="w-14 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2 py-1 text-center" />
                </label>
                <label className="flex items-center gap-1.5">
                  <span className="text-slate-500">Delay (sec):</span>
                  <input type="number" min={2} max={30} value={delaySeconds} onChange={(e) => setDelaySeconds(Number(e.target.value) || 4)} className="w-14 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2 py-1 text-center" />
                </label>
                <span className="text-[11px] text-slate-500">
                  Gmail Setup: Enable 2-Step Verification → search "App passwords" in Google Account → paste the 16-letter code here.
                </span>
              </div>
              <button disabled={testingEmail} onClick={handleConnectEmail} className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm transition disabled:opacity-60">
                {testingEmail ? 'Verifying Login...' : 'Test & Save Email Connection'}
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold flex items-center gap-2">
            <Mail className="w-6 h-6 text-indigo-600" />
            Automated Outreach Queue ({outreachQueue.length})
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Review each recipient email, click Scan Page if empty, and send throttled applications with tailored PDF CVs attached.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-2 px-3 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs font-medium cursor-pointer">
            <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} />
            Safe Dry-Run Test
          </label>
          <button onClick={selectAllReadyWithEmail} className="inline-flex items-center gap-1 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold">
            <CheckCheck className="w-3.5 h-3.5" /> Select Ready
          </button>
          <button disabled={busy || selectedIds.length === 0} onClick={handleApproveAndSend} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold disabled:opacity-50">
            <Send className="w-4 h-4" />
            {busy ? 'Sending Batch...' : dryRun ? `Simulate Send (${selectedIds.length})` : `Send Live (${selectedIds.length})`}
          </button>
        </div>
      </div>

      <div className="rounded-xl bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 p-3.5 text-xs flex items-center gap-2 text-indigo-800 dark:text-indigo-200">
        <Shield className="w-4 h-4 shrink-0" />
        Mode:{' '}
        <strong>
          {dryRun
            ? 'Safe Dry-Run Simulation (No real emails sent)'
            : emailStatus?.connected
              ? `LIVE via ${emailStatus.email_address} (${emailStatus.delay_seconds}s throttle, ${emailStatus.daily_limit}/day cap)`
              : 'Connect your email above first to send live!'}
        </strong>
      </div>

      {!outreachQueue.length ? (
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center text-sm text-slate-500">
          Your outreach queue is empty. Go to <strong>2. Matched Jobs</strong>, check companies, and click <strong>Bulk Tailor CV & Queue Emails</strong>.
        </div>
      ) : (
        <div className="space-y-3">
          {outreachQueue.map((item) => (
            <div key={item.id} className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-4 flex flex-col sm:flex-row gap-4">
              <div className="flex items-start gap-3 flex-1">
                <input type="checkbox" checked={selectedIds.includes(item.id)} onChange={() => toggleSelect(item.id)} className="mt-1 rounded text-indigo-600" />
                <div className="space-y-2 flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-sm">{item.company}</span>
                    <span className="text-xs text-slate-500">({item.job_title})</span>
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300">{item.status}</span>
                    {item.tailored_cv_id && (
                      <a href={api.tailoredPdfUrl(item.tailored_cv_id)} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300 hover:underline">
                        <Download className="w-3 h-3" /> Tailored PDF Attached
                      </a>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      defaultValue={item.recipient_email}
                      onBlur={(e) => { if (e.target.value.trim() !== item.recipient_email) handleUpdateEmail(item, e.target.value.trim()); }}
                      placeholder="No public email on listing — click Scan Page, type email, or use Apply Directly"
                      className="flex-1 min-w-[230px] rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs font-mono"
                    />
                    <button disabled={scanningId === item.id} onClick={() => handleScanRowEmail(item)} className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-semibold">
                      <Search className="w-3 h-3 text-indigo-600" /> {scanningId === item.id ? 'Scanning...' : 'Scan Page'}
                    </button>
                    {item.apply_url && (
                      <a href={item.apply_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 text-xs font-semibold">
                        Apply Directly <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>

                  <div className="text-xs text-slate-600 dark:text-slate-300"><strong>Subject:</strong> {item.subject}</div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">{item.body}</p>
                  {item.delivery_note && (
                    <div className="text-[11px] text-emerald-600 dark:text-emerald-400">
                      {item.delivery_note} {item.scheduled_follow_up ? `• Follow-up: ${item.scheduled_follow_up}` : ''}
                    </div>
                  )}
                </div>
              </div>
              <button onClick={() => handleDelete(item.id)} className="self-start p-2 rounded-lg text-slate-400 hover:text-red-500">
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
