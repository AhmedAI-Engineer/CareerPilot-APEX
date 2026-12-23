// Automatic Confirmation Page Detector (Greenhouse, Lever, Workable, Ashby, Workday, SmartRecruiters)
(function () {
  const CONFIRM_REGEX = /(thank\s+you\s+for\s+applying|application\s+(has\s+been\s+)?(submitted|received)|thanks\s+for\s+your\s+application|we\s+have\s+received\s+your\s+application)/i;
  let alreadySynced = false;

  function checkAndSync() {
    if (alreadySynced) return;
    const text = (document.body?.innerText || '').slice(0, 4000);
    if (!CONFIRM_REGEX.test(text) && !/thank|confirmation|submitted/i.test(document.title || '')) return;

    alreadySynced = true;
    chrome.storage.local.get(['cpApiUrl', 'cpToken'], async (res) => {
      const base = (res.cpApiUrl || 'http://127.0.0.1:8000').replace(/\/+$/, '');
      const tok = res.cpToken || '';
      const hostParts = window.location.hostname.replace(/^www\.|^boards\.|^jobs\.|^apply\./, '').split('.');
      const pathSlug = window.location.pathname.split('/').filter(Boolean)[0] || hostParts[0];
      const company = (hostParts[0] === 'greenhouse' || hostParts[0] === 'lever' || hostParts[0] === 'workable' || hostParts[0] === 'ashbyhq')
        ? pathSlug
        : hostParts[0];

      try {
        const headers = { 'Content-Type': 'application/json', ...(tok ? { Authorization: `Bearer ${tok}` } : {}) };
        const resp = await fetch(`${base}/api/extension/track-applied`, {
          method: 'POST',
          headers,
          body: JSON.stringify({
            company: company.charAt(0).toUpperCase() + company.slice(1),
            job_title: (document.title || 'External Portal Role').slice(0, 80),
            apply_url: window.location.href,
            source: 'chrome_extension_auto',
            notes: 'Auto-detected submission confirmation page by CareerPilot Chrome Extension',
          }),
        });
        if (resp.ok) {
          const banner = document.createElement('div');
          banner.textContent = '✓ CareerPilot automatically marked this job as APPLIED in your Kanban Tracker!';
          banner.style.cssText = 'position:fixed;bottom:18px;right:18px;z-index:999999;background:#059669;color:#fff;padding:12px 16px;border-radius:12px;font-family:Inter,sans-serif;font-size:13px;font-weight:700;box-shadow:0 10px 25px rgba(0,0,0,.25);';
          document.body.appendChild(banner);
          setTimeout(() => banner.remove(), 6000);
        }
      } catch {
        // CareerPilot backend not running locally
      }
    });
  }

  setTimeout(checkAndSync, 1500);
  const observer = new MutationObserver(() => checkAndSync());
  observer.observe(document.documentElement, { childList: true, subtree: true });
})();
