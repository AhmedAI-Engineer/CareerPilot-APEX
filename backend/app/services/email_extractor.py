from __future__ import annotations
import re
from typing import List, Tuple
from ..models import EmailSourceType

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,12}")
MAILTO_REGEX = re.compile(r"mailto:([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,12})", re.IGNORECASE)
STRIP_CHARS = ".,;:<>()[]'\""

IGNORED_DOMAINS = {
    "example.com", "example.org", "example.net", "test.com", "domain.com",
    "sentry.io", "wixpress.com", "w3.org", "schema.org", "github.com",
    "googleapis.com", "googleusercontent.com", "cloudflare.com", "gravatar.com",
    "remotive.com", "remoteok.com", "arbeitnow.com", "themuse.com", "jobicy.com", "himalayas.app",
}
IGNORED_PREFIXES = (
    "noreply", "no-reply", "donotreply", "do-not-reply", "bounce", "mailer-daemon",
    "postmaster", "webmaster", "privacy", "legal", "dmca", "abuse", "security",
    "support", "billing", "press", "media",
)
PREFERRED_PREFIXES = (
    "careers", "career", "jobs", "job", "hiring", "talent", "recruit",
    "recruiting", "recruitment", "hr", "people", "apply", "applications",
)


def _is_valid_hiring_email(email: str) -> bool:
    low = email.lower().strip(STRIP_CHARS)
    if "@" not in low or len(low) > 90:
        return False
    local, domain = low.split("@", 1)
    if any(domain == d or domain.endswith("." + d) for d in IGNORED_DOMAINS):
        return False
    if any(low.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")):
        return False
    if any(local.startswith(pref) for pref in IGNORED_PREFIXES):
        return False
    return "example" not in domain


def extract_emails_from_text(text: str, company: str = "") -> List[str]:
    if not text:
        return []
    clean_company = re.sub(r"[^a-z0-9]", "", (company or "").lower())
    found = MAILTO_REGEX.findall(text) + EMAIL_REGEX.findall(text)
    unique: List[str] = []
    seen = set()
    for e in found:
        el = e.lower().strip(STRIP_CHARS)
        if el not in seen and _is_valid_hiring_email(el):
            seen.add(el)
            unique.append(el)

    def score(email: str) -> int:
        local, domain = email.split("@", 1)
        s = 50 if any(p in local for p in PREFERRED_PREFIXES) else 0
        if clean_company and len(clean_company) >= 3 and clean_company in domain:
            s += 35
        return s

    unique.sort(key=score, reverse=True)
    return unique


async def scan_job_page_for_emails(apply_url: str, company: str = "", description: str = "") -> Tuple[str, List[str], EmailSourceType, str]:
    from_desc = extract_emails_from_text(description, company=company)
    if from_desc:
        return from_desc[0], from_desc[:5], "job_description", f"Found directly in job description ({len(from_desc)} email(s))."
    if not apply_url or not apply_url.startswith(("http://", "https://")) or httpx is None:
        return "", [], "none", "No public email listed; apply directly via the official portal link."
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; CareerPilot/4.0)"}
        async with httpx.AsyncClient(timeout=7.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get(apply_url)
            if resp.status_code >= 400:
                return "", [], "none", f"Public page returned HTTP {resp.status_code}; use Apply Directly."
            normalized = re.sub(r"\s*(\[at\]|\(at\))\s*", "@", resp.text[:250000], flags=re.IGNORECASE)
            found = extract_emails_from_text(normalized, company=company)
            if found:
                return found[0], found[:5], "job_page_scan", f"Extracted directly from public job page ({len(found)} email(s))."
            return "", [], "none", "Employer uses an online ATS form with no public email. Use Apply Directly or enter a recruiter email manually."
    except Exception:
        return "", [], "none", "Could not scan external job page. Use Apply Directly or enter a recruiter email manually."
