import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Chrome,
  Copy,
  Cpu,
  Globe2,
  Linkedin,
  MessageSquareQuote,
  Plus,
  Sparkles,
  Trash2,
  Users,
} from 'lucide-react';
import { api, getAuthToken } from '../api';
import { useApp } from '../context/AppContext';
import type { LinkedInOptimizationResult, NetworkContact, SavedAnswer } from '../types';

export const CareerToolkit: React.FC = () => {
  const { profile, integrations, systemHealth, refreshWorkspace, notify } = useApp();
  const [subTab, setSubTab] = useState<'connectors' | 'linkedin' | 'qa' | 'contacts' | 'extension'>('connectors');

  // LinkedIn Optimizer state
  const [liRole, setLiRole] = useState(profile?.headline || '');
  const [liRes, setLiRes] = useState<LinkedInOptimizationResult | null>(null);
  const [liBusy, setLiBusy] = useState(false);

  // Q&A Bank state
  const [qaList, setQaList] = useState<SavedAnswer[]>([]);
  const [qaCat, setQaCat] = useState<SavedAnswer['category']>('Motivation');
  const [qaQ, setQaQ] = useState('');
  const [qaA, setQaA] = useState('');

  // Contacts CRM state
  const [contacts, setContacts] = useState<NetworkContact[]>([]);
  const [cName, setCName] = useState('');
  const [cRole, setCRole] = useState('Hiring Manager / Recruiter');
  const [cCompany, setCCompany] = useState('');
  const [cEmail, setCEmail] = useState('');
  const [cLinkedin, setCLinkedin] = useState('');

  // 8-Provider AI Router + Global Job APIs state
  const [preferredLlm, setPreferredLlm] = useState<string>(integrations?.preferred_llm || 'auto');
  const [gemini, setGemini] = useState('');
  const [groq, setGroq] = useState('');
  const [deepseek, setDeepseek] = useState('');
  const [xaiGrok, setXaiGrok] = useState('');
  const [openrouter, setOpenrouter] = useState('');
  const [cerebras, setCerebras] = useState('');
  const [huggingface, setHuggingface] = useState('');
  const [ollamaModel, setOllamaModel] = useState('llama3.2');

  const [jsearch, setJsearch] = useState('');
  const [serpapi, setSerpapi] = useState('');
  const [jooble, setJooble] = useState('');
  const [adzunaId, setAdzunaId] = useState('');
  const [adzunaKey, setAdzunaKey] = useState('');
  const [findwork, setFindwork] = useState('');
  const [savingKeys, setSavingKeys] = useState(false);

  useEffect(() => {
    api.listQaBank().then(setQaList).catch(() => {});
    api.listContacts().then(setContacts).catch(() => {});
  }, []);

  useEffect(() => {
    if (integrations?.preferred_llm) setPreferredLlm(integrations.preferred_llm);
  }, [integrations?.preferred_llm]);

  const copyText = async (txt: string, label: string) => {
    try {
      await navigator.clipboard.writeText(txt);
      notify(`Copied ${label} to clipboard!`, 'success');
    } catch {
      notify('Select and copy manually.', 'info');
    }
  };

  const handleOptimizeLinkedIn = async () => {
    if (!profile) return notify('Add your CV in Step 1 first.', 'error');
    setLiBusy(true);
    try {
      const res = await api.optimizeLinkedIn(profile, liRole || profile.headline);
      setLiRes(res);
      notify(`Generated SEO-optimized LinkedIn profile (${res.seo_score}/100)!`, 'success');
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Optimization failed', 'error');
    } finally {
      setLiBusy(false);
    }
  };

  const handleAddQa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qaQ.trim() || !qaA.trim()) return;
    const item = await api.createQaAnswer({ category: qaCat, question: qaQ.trim(), answer: qaA.trim() });
    setQaList((prev) => [item, ...prev]);
    setQaQ('');
    setQaA('');
    notify('Saved reusable answer to your Q&A Bank!', 'success');
  };

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cName.trim() || !cCompany.trim()) return;
    const item = await api.createContact({
      name: cName.trim(),
      role: cRole.trim(),
      company: cCompany.trim(),
      email: cEmail.trim(),
      linkedin_url: cLinkedin.trim(),
      status: 'To Reach Out',
      notes: '',
    });
    setContacts((prev) => [item, ...prev]);
    setCName('');
    setCCompany('');
    setCEmail('');
    setCLinkedin('');
    notify(`Added ${item.name} (${item.company}) to Recruiter CRM!`, 'success');
  };

  const handleContactStatus = async (c: NetworkContact, status: NetworkContact['status']) => {
    const updated = await api.updateContact(c.id, {
      name: c.name,
      role: c.role,
      company: c.company,
      email: c.email,
      linkedin_url: c.linkedin_url,
      status,
      notes: c.notes,
    });
    setContacts((prev) => prev.map((x) => (x.id === c.id ? updated : x)));
  };

  const handleSaveKeys = async () => {
    setSavingKeys(true);
    try {
      const payload: Record<string, string> = {
        preferred_llm: preferredLlm,
      };
      if (ollamaModel.trim()) payload.ollama_model = ollamaModel.trim();
      if (gemini.trim()) payload.gemini_api_key = gemini.trim();
      if (groq.trim()) payload.groq_api_key = groq.trim();
      if (deepseek.trim()) payload.deepseek_api_key = deepseek.trim();
      if (xaiGrok.trim()) payload.xai_grok_api_key = xaiGrok.trim();
      if (openrouter.trim()) payload.openrouter_api_key = openrouter.trim();
      if (cerebras.trim()) payload.cerebras_api_key = cerebras.trim();
      if (huggingface.trim()) payload.huggingface_api_key = huggingface.trim();

      if (jsearch.trim()) payload.jsearch_rapidapi_key = jsearch.trim();
      if (serpapi.trim()) payload.serpapi_key = serpapi.trim();
      if (jooble.trim()) payload.jooble_api_key = jooble.trim();
      if (adzunaId.trim()) payload.adzuna_app_id = adzunaId.trim();
      if (adzunaKey.trim()) payload.adzuna_app_key = adzunaKey.trim();
      if (findwork.trim()) payload.findwork_api_key = findwork.trim();

      await api.saveIntegrations(payload);
      setGemini('');
      setGroq('');
      setDeepseek('');
      setXaiGrok('');
      setOpenrouter('');
      setCerebras('');
      setHuggingface('');
      setJsearch('');
      setSerpapi('');
      setJooble('');
      setAdzunaId('');
      setAdzunaKey('');
      setFindwork('');
      await refreshWorkspace();
      notify('AI Router & Job Feed API keys saved securely to your workspace!', 'success');
    } catch {
      notify('Save failed', 'error');
    } finally {
      setSavingKeys(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-extrabold flex items-center gap-2">
          <Cpu className="w-6 h-6 text-indigo-500" />
          Multi-LLM AI Router, Job APIs & Career Power Toolkit
        </h2>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400">
          Connect Gemini, Groq, DeepSeek, xAI Grok, OpenRouter (300+ open-source models), Cerebras, HuggingFace & Local Ollama — plus LinkedIn SEO, Q&A Bank, Recruiter CRM & Chrome Autofill.
        </p>
      </div>

      {/* Sub-Navigation Pills */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'connectors', label: '8-LLM AI Router & Job APIs', icon: Cpu },
          { id: 'linkedin', label: 'LinkedIn SEO & Referrals', icon: Linkedin },
          { id: 'qa', label: `Saved Q&A Bank (${qaList.length})`, icon: MessageSquareQuote },
          { id: 'contacts', label: `Recruiter CRM (${contacts.length})`, icon: Users },
          { id: 'extension', label: 'Chrome Autofill Extension', icon: Chrome },
        ].map((t) => {
          const Icon = t.icon;
          const active = subTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setSubTab(t.id as typeof subTab)}
              className={`inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-extrabold border transition ${
                active
                  ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white border-indigo-600 shadow-md shadow-indigo-600/20'
                  : 'bg-white dark:bg-[#0D1324] border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
              }`}
            >
              <Icon className="w-4 h-4" /> {t.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: 8-PROVIDER AI ROUTER & JOB AGGREGATOR APIS */}
      {subTab === 'connectors' && (
        <div className="space-y-6">
          <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-5 shadow-sm">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
              <div>
                <h3 className="font-display font-bold text-base flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-cyan-500" /> Universal 8-Provider AI & Open-Source LLM Router
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Active Engine: <strong className="text-emerald-600 dark:text-emerald-400">{systemHealth?.llm_mode || 'heuristic (instant zero-cost)'}</strong>. Automatic failover routes across all connected providers!
                </p>
              </div>
              <select
                value={preferredLlm}
                onChange={(e) => setPreferredLlm(e.target.value)}
                className="rounded-xl border border-indigo-300 dark:border-indigo-700 bg-indigo-50/70 dark:bg-indigo-950/60 px-3.5 py-2 text-xs font-extrabold text-indigo-800 dark:text-cyan-300"
              >
                <option value="auto">Router: Smart Auto-Failover (Recommended)</option>
                <option value="gemini">Prefer: Google Gemini 2.5 Flash</option>
                <option value="groq">Prefer: Groq Open-Source (Llama 3.3 70B)</option>
                <option value="deepseek">Prefer: DeepSeek-V3 / R1</option>
                <option value="grok">Prefer: xAI Grok-2</option>
                <option value="openrouter">Prefer: OpenRouter (300+ Free/OSS Models)</option>
                <option value="cerebras">Prefer: Cerebras Wafer-Scale Llama 3.3</option>
                <option value="huggingface">Prefer: HuggingFace Qwen 2.5 72B</option>
                <option value="ollama">Prefer: Local Ollama (100% Offline OSS)</option>
                <option value="heuristic">Prefer: Instant Deterministic Engine</option>
              </select>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {[
                { label: 'Google Gemini API (Free Tier at aistudio.google.com)', val: gemini, set: setGemini, ok: integrations?.gemini_connected, ph: 'AIzaSy...' },
                { label: 'Groq Cloud Open-Source (Free Llama 3.3 70B)', val: groq, set: setGroq, ok: integrations?.groq_connected, ph: 'gsk_...' },
                { label: 'DeepSeek API (DeepSeek-V3 / R1)', val: deepseek, set: setDeepseek, ok: integrations?.deepseek_connected, ph: 'sk-...' },
                { label: 'xAI Grok API (console.x.ai)', val: xaiGrok, set: setXaiGrok, ok: integrations?.xai_grok_connected, ph: 'xai-...' },
                { label: 'OpenRouter API (300+ Free & Open-Source Models)', val: openrouter, set: setOpenrouter, ok: integrations?.openrouter_connected, ph: 'sk-or-v1-...' },
                { label: 'Cerebras Ultra-Fast Open-Source (Llama 3.3 70B)', val: cerebras, set: setCerebras, ok: integrations?.cerebras_connected, ph: 'csk-...' },
                { label: 'HuggingFace Serverless Inference (Qwen 2.5 72B)', val: huggingface, set: setHuggingface, ok: integrations?.huggingface_connected, ph: 'hf_...' },
              ].map((item) => (
                <div key={item.label} className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1.5">
                  <div className="flex justify-between items-center text-xs font-bold">
                    <span>{item.label}</span>
                    {item.ok && (
                      <span className="text-emerald-600 dark:text-emerald-400 inline-flex items-center gap-1 text-[11px]">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Connected
                      </span>
                    )}
                  </div>
                  <input
                    type="password"
                    value={item.val}
                    onChange={(e) => item.set(e.target.value)}
                    placeholder={item.ok ? '•••••••••••••••• (Saved — enter new to replace)' : item.ph}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs font-mono"
                  />
                </div>
              ))}

              <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1.5">
                <div className="flex justify-between items-center text-xs font-bold">
                  <span>Local Ollama Model (http://localhost:11434)</span>
                  <span className="text-cyan-600 dark:text-cyan-400 text-[11px]">Zero-Key Local OSS</span>
                </div>
                <input
                  value={ollamaModel}
                  onChange={(e) => setOllamaModel(e.target.value)}
                  placeholder="llama3.2, deepseek-r1:8b, qwen2.5:7b"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-2 text-xs font-mono"
                />
              </div>
            </div>

            <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-3">
              <div>
                <h4 className="font-display font-bold text-sm flex items-center gap-1.5">
                  <Globe2 className="w-4 h-4 text-indigo-500" /> Global Job Aggregator APIs (Unlock Live LinkedIn, Indeed, Glassdoor & Bayt)
                </h4>
                <p className="text-xs text-slate-500">
                  16+ Keyless Direct ATS & Public APIs (Greenhouse, Ashby, Lever, Workable, SmartRecruiters, WeWorkRemotely, WorkingNomads, YC/HN, Remotive, Jobicy, Himalayas, Arbeitnow) work automatically! Add optional keys below for 10x country volume:
                </p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1">
                  <div className="flex justify-between text-xs font-bold">
                    <span>JSearch RapidAPI (LinkedIn/Indeed)</span>
                    {integrations?.jsearch_connected && <span className="text-emerald-500">✓</span>}
                  </div>
                  <input type="password" value={jsearch} onChange={(e) => setJsearch(e.target.value)} placeholder="RapidAPI Key" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs" />
                </div>
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1">
                  <div className="flex justify-between text-xs font-bold">
                    <span>SerpAPI Google Jobs (250 Free/mo)</span>
                    {integrations?.serpapi_connected && <span className="text-emerald-500">✓</span>}
                  </div>
                  <input type="password" value={serpapi} onChange={(e) => setSerpapi(e.target.value)} placeholder="SerpAPI Key" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs" />
                </div>
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1">
                  <div className="flex justify-between text-xs font-bold">
                    <span>Jooble API (60+ Countries Free)</span>
                    {integrations?.jooble_connected && <span className="text-emerald-500">✓</span>}
                  </div>
                  <input type="password" value={jooble} onChange={(e) => setJooble(e.target.value)} placeholder="Jooble Key" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs" />
                </div>
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1">
                  <div className="flex justify-between text-xs font-bold">
                    <span>Adzuna App ID</span>
                    {integrations?.adzuna_connected && <span className="text-emerald-500">✓</span>}
                  </div>
                  <input value={adzunaId} onChange={(e) => setAdzunaId(e.target.value)} placeholder="Adzuna App ID" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs" />
                </div>
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1">
                  <div className="text-xs font-bold">Adzuna App Key</div>
                  <input type="password" value={adzunaKey} onChange={(e) => setAdzunaKey(e.target.value)} placeholder="Adzuna App Key" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs" />
                </div>
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 space-y-1">
                  <div className="flex justify-between text-xs font-bold">
                    <span>Findwork.dev Token</span>
                    {integrations?.findwork_connected && <span className="text-emerald-500">✓</span>}
                  </div>
                  <input type="password" value={findwork} onChange={(e) => setFindwork(e.target.value)} placeholder="Findwork Token" className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-3 py-1.5 text-xs" />
                </div>
              </div>
            </div>

            <button
              disabled={savingKeys}
              onClick={handleSaveKeys}
              className="px-6 py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-xs sm:text-sm font-extrabold shadow-lg shadow-indigo-600/20 transition"
            >
              {savingKeys ? 'Saving Vault...' : 'Save AI Router & Job Feed Configuration'}
            </button>
          </div>
        </div>
      )}

      {/* TAB 2: LINKEDIN OPTIMIZER */}
      {subTab === 'linkedin' && (
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-5 shadow-sm">
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              value={liRole}
              onChange={(e) => setLiRole(e.target.value)}
              placeholder="Target Role for LinkedIn SEO (e.g. AI Engineer, Registered Nurse, Financial Analyst)"
              className="flex-1 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3.5 py-2.5 text-sm"
            />
            <button
              disabled={liBusy}
              onClick={handleOptimizeLinkedIn}
              className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shrink-0"
            >
              {liBusy ? 'Optimizing...' : 'Generate LinkedIn SEO & Referral DM'}
            </button>
          </div>

          {liRes && (
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 rounded-2xl bg-emerald-500/10 border border-emerald-500/25">
                <span className="font-bold text-sm text-emerald-800 dark:text-emerald-300">LinkedIn Recruiter Boolean Searchability Score</span>
                <span className="text-xl font-extrabold text-emerald-600 dark:text-emerald-400">{liRes.seo_score} / 100</span>
              </div>

              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/60 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase text-indigo-600 dark:text-cyan-400">Optimized LinkedIn Headline</span>
                  <button onClick={() => copyText(liRes.headline, 'Headline')} className="text-xs font-bold text-indigo-600 inline-flex items-center gap-1">
                    <Copy className="w-3.5 h-3.5" /> Copy
                  </button>
                </div>
                <p className="text-sm font-semibold">{liRes.headline}</p>
              </div>

              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/60 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase text-indigo-600 dark:text-cyan-400">Optimized About Section</span>
                  <button onClick={() => copyText(liRes.about_section, 'About Section')} className="text-xs font-bold text-indigo-600 inline-flex items-center gap-1">
                    <Copy className="w-3.5 h-3.5" /> Copy
                  </button>
                </div>
                <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-700 dark:text-slate-300">{liRes.about_section}</pre>
              </div>

              <div className="p-4 rounded-2xl bg-violet-500/10 border border-violet-500/25 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase text-violet-700 dark:text-violet-300">Insider Referral Request Message (Jobright Style)</span>
                  <button onClick={() => copyText(liRes.referral_template, 'Referral Message')} className="text-xs font-bold text-violet-600 inline-flex items-center gap-1">
                    <Copy className="w-3.5 h-3.5" /> Copy
                  </button>
                </div>
                <p className="text-xs leading-relaxed">{liRes.referral_template}</p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: SAVED Q&A BANK */}
      {subTab === 'qa' && (
        <div className="space-y-4">
          <form onSubmit={handleAddQa} className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-3">
            <h3 className="font-bold text-sm">Add Reusable Application Answer (Synced to Chrome Autofill)</h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <select
                value={qaCat}
                onChange={(e) => setQaCat(e.target.value as SavedAnswer['category'])}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs font-bold"
              >
                <option value="Motivation">Motivation</option>
                <option value="Work Authorization">Work Authorization</option>
                <option value="Salary & Notice">Salary & Notice</option>
                <option value="Experience">Experience</option>
                <option value="Custom">Custom</option>
              </select>
              <input
                required
                value={qaQ}
                onChange={(e) => setQaQ(e.target.value)}
                placeholder="Common application question..."
                className="sm:col-span-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs"
              />
            </div>
            <textarea
              required
              rows={3}
              value={qaA}
              onChange={(e) => setQaA(e.target.value)}
              placeholder="Your polished reusable answer..."
              className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs"
            />
            <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold">
              <Plus className="w-3.5 h-3.5" /> Save Answer
            </button>
          </form>

          <div className="space-y-3">
            {qaList.map((qa) => (
              <div key={qa.id} className="bg-white dark:bg-[#0D1324] rounded-2xl border border-slate-200 dark:border-slate-800 p-4 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-indigo-500/15 text-indigo-700 dark:text-cyan-300">{qa.category}</span>
                    <div className="font-bold text-sm mt-1">{qa.question}</div>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => copyText(qa.answer, 'Answer')}
                      className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-bold inline-flex items-center gap-1"
                    >
                      <Copy className="w-3 h-3" /> Copy
                    </button>
                    <button
                      onClick={async () => {
                        await api.deleteQaAnswer(qa.id);
                        setQaList((p) => p.filter((x) => x.id !== qa.id));
                      }}
                      className="p-1.5 text-slate-400 hover:text-red-500"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{qa.answer}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: RECRUITER CRM */}
      {subTab === 'contacts' && (
        <div className="space-y-4">
          <form onSubmit={handleAddContact} className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-3">
            <h3 className="font-bold text-sm">Add Recruiter, Hiring Manager, or Insider Referral Contact</h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <input required value={cName} onChange={(e) => setCName(e.target.value)} placeholder="Contact Name *" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              <input required value={cCompany} onChange={(e) => setCCompany(e.target.value)} placeholder="Company *" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              <input value={cRole} onChange={(e) => setCRole(e.target.value)} placeholder="Role (e.g. Tech Recruiter)" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              <input value={cEmail} onChange={(e) => setCEmail(e.target.value)} placeholder="Email (optional)" className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
              <input value={cLinkedin} onChange={(e) => setCLinkedin(e.target.value)} placeholder="LinkedIn Profile URL (optional)" className="sm:col-span-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-3 py-2 text-xs" />
            </div>
            <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold">
              <Plus className="w-3.5 h-3.5" /> Add Contact
            </button>
          </form>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {contacts.map((c) => (
              <div key={c.id} className="bg-white dark:bg-[#0D1324] rounded-2xl border border-slate-200 dark:border-slate-800 p-4 flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="font-bold text-sm">
                    {c.name} <span className="text-xs font-normal text-slate-500">• {c.role}</span>
                  </div>
                  <div className="text-xs font-bold text-indigo-600 dark:text-cyan-400">{c.company}</div>
                  {c.email && <div className="text-xs font-mono text-slate-500">{c.email}</div>}
                  <select
                    value={c.status}
                    onChange={(e) => handleContactStatus(c, e.target.value as NetworkContact['status'])}
                    className="mt-1 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 px-2 py-1 text-[11px] font-bold"
                  >
                    {['To Reach Out', 'Contacted', 'Replied', 'Referred'].map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
                <button
                  onClick={async () => {
                    await api.deleteContact(c.id);
                    setContacts((p) => p.filter((x) => x.id !== c.id));
                  }}
                  className="p-1.5 text-slate-400 hover:text-red-500"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: CHROME EXTENSION */}
      {subTab === 'extension' && (
        <div className="bg-white dark:bg-[#0D1324] rounded-3xl border border-slate-200 dark:border-slate-800 p-6 space-y-5">
          <div className="flex items-start gap-3">
            <div className="h-12 w-12 rounded-2xl bg-emerald-500/15 text-emerald-500 flex items-center justify-center shrink-0">
              <Chrome className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-display text-lg font-bold">CareerPilot APEX Chrome Autofill & Auto-Tracker Extension</h3>
              <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">
                Autofills Workday, Greenhouse, Lever, Ashby, Workable & SmartRecruiters applications in 1 click AND auto-detects submission confirmation screens to log cards straight to your Kanban CRM!
              </p>
            </div>
          </div>

          <ol className="list-decimal pl-5 space-y-2 text-xs text-slate-700 dark:text-slate-300">
            <li>Open Chrome and navigate to <strong className="font-mono">chrome://extensions</strong>.</li>
            <li>Toggle ON <strong>Developer mode</strong> (top-right).</li>
            <li>Click <strong>Load unpacked</strong> and select the <strong className="font-mono">careerpilot\chrome-extension</strong> folder.</li>
            <li>Paste your private Workspace Sync Token below into the extension popup.</li>
          </ol>

          <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="text-xs">
              <div className="font-bold">Private Extension Sync Token</div>
              <div className="font-mono text-[11px] text-slate-500 truncate max-w-md">
                {getAuthToken() ? `${getAuthToken().slice(0, 30)}••••••••••••` : 'Active session required'}
              </div>
            </div>
            <button
              onClick={() => copyText(getAuthToken(), 'Extension Token')}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold inline-flex items-center gap-1.5 shrink-0"
            >
              <Copy className="w-3.5 h-3.5" /> Copy Sync Token
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
