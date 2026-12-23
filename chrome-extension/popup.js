const apiUrlEl = document.getElementById('apiUrl');
const tokenEl = document.getElementById('token');
const statusEl = document.getElementById('status');

function setStatus(msg, color = '#38bdf8') {
  statusEl.style.color = color;
  statusEl.textContent = msg;
}

chrome.storage.local.get(['cpApiUrl', 'cpToken'], (res) => {
  if (res.cpApiUrl) apiUrlEl.value = res.cpApiUrl;
  if (res.cpToken) tokenEl.value = res.cpToken;
});

document.getElementById('saveBtn').addEventListener('click', () => {
  chrome.storage.local.set(
    { cpApiUrl: apiUrlEl.value.trim().replace(/\/+$/, ''), cpToken: tokenEl.value.trim() },
    () => setStatus('Connection saved! Ready to autofill & auto-track.', '#34d399')
  );
});

document.getElementById('autofillBtn').addEventListener('click', async () => {
  const base = apiUrlEl.value.trim().replace(/\/+$/, '') || 'http://127.0.0.1:8000';
  const tok = tokenEl.value.trim();
  setStatus('Fetching your CareerPilot profile...');
  try {
    const headers = tok ? { Authorization: `Bearer ${tok}` } : {};
    const resp = await fetch(`${base}/api/extension/profile`, { headers });
    if (!resp.ok) throw new Error(`API error (${resp.status})`);
    const data = await resp.json();
    if (!data.profile) throw new Error('Upload your CV in CareerPilot first.');

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: (profile) => {
        const setVal = (el, val) => {
          if (!el || !val) return false;
          const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set
            || Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value')?.set;
          if (nativeSetter) nativeSetter.call(el, val);
          else el.value = val;
          el.dispatchEvent(new Event('input', { bubbles: true }));
          el.dispatchEvent(new Event('change', { bubbles: true }));
          return true;
        };
        const names = (profile.full_name || '').trim().split(/\s+/);
        const first = names[0] || '';
        const last = names.slice(1).join(' ') || '';
        const linkedin = (profile.links || []).find((l) => l.toLowerCase().includes('linkedin')) || '';
        const github = (profile.links || []).find((l) => l.toLowerCase().includes('github')) || (profile.links || [])[0] || '';

        let filled = 0;
        const inputs = document.querySelectorAll('input, textarea');
        inputs.forEach((el) => {
          if (el.type === 'hidden' || el.type === 'file' || el.disabled) return;
          const hint = `${el.name || ''} ${el.id || ''} ${el.placeholder || ''} ${el.getAttribute('aria-label') || ''}`.toLowerCase();
          if (hint.includes('first') && hint.includes('name')) { if (setVal(el, first)) filled++; }
          else if (hint.includes('last') && hint.includes('name')) { if (setVal(el, last)) filled++; }
          else if ((hint.includes('full') && hint.includes('name')) || hint.trim() === 'name') { if (setVal(el, profile.full_name)) filled++; }
          else if (el.type === 'email' || hint.includes('email')) { if (setVal(el, profile.email)) filled++; }
          else if (el.type === 'tel' || hint.includes('phone') || hint.includes('mobile')) { if (setVal(el, profile.phone)) filled++; }
          else if (hint.includes('location') || hint.includes('city')) { if (setVal(el, profile.location)) filled++; }
          else if (hint.includes('linkedin')) { if (setVal(el, linkedin)) filled++; }
          else if (hint.includes('github') || hint.includes('portfolio') || hint.includes('website')) { if (setVal(el, github)) filled++; }
        });
        return filled;
      },
      args: [data.profile],
    });
    setStatus('Autofilled form fields! Review your answers, upload your tailored PDF, and click Submit.', '#34d399');
  } catch (err) {
    setStatus(err.message || 'Autofill failed', '#f87171');
  }
});

document.getElementById('trackBtn').addEventListener('click', async () => {
  const base = apiUrlEl.value.trim().replace(/\/+$/, '') || 'http://127.0.0.1:8000';
  const tok = tokenEl.value.trim();
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  const title = tab.title || 'External Application';
  const host = new URL(tab.url).hostname.replace(/^www\.|^boards\.|^jobs\.|^apply\./, '').split('.')[0];
  try {
    const headers = { 'Content-Type': 'application/json', ...(tok ? { Authorization: `Bearer ${tok}` } : {}) };
    const resp = await fetch(`${base}/api/extension/track-applied`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        company: host.charAt(0).toUpperCase() + host.slice(1),
        job_title: title.slice(0, 80),
        apply_url: tab.url,
        source: 'chrome_extension',
      }),
    });
    if (!resp.ok) throw new Error(`Sync failed (${resp.status})`);
    setStatus('Logged as APPLIED in your CareerPilot Kanban Tracker!', '#34d399');
  } catch (err) {
    setStatus(err.message || 'Could not log application', '#f87171');
  }
});
