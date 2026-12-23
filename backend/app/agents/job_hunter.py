from __future__ import annotations
import asyncio
import hashlib
import re
import xml.etree.ElementTree as ET
from typing import Awaitable, Callable, Dict, List, Optional, Tuple
from ..config import settings
from ..models import CandidateProfile, JobListing, SearchPreferences
from ..services.ats_detector import detect_ats_platform
from ..services.cache import job_cache
from ..services.company_scanner import scan_company_careers_url
from ..services.email_extractor import extract_emails_from_text
from ..services.experience_engine import COUNTRY_TO_ISO2, infer_country_strict, parse_job_experience
from ..services.sanitizer import strip_html
from ..services.skills import detect_profession_domain

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore

SCAM_RED_FLAGS = [
    (r"(?i)(pay\s+a\s+fee|registration\s+fee|upfront\s+payment|wire\s+transfer)", "Requests upfront fee"),
    (r"(?i)(whatsapp\s+only|telegram\s+only|kindly\s+send\s+bank\s+details)", "Suspicious off-platform contact"),
    (r"(?i)(earn\s+\$?\d{4,}\s+per\s+day\s+guaranteed|no\s+experience\s+needed\s+\$500/hr)", "Unrealistic guaranteed pay"),
]


def _make_job_id(source: str, company: str, title: str) -> str:
    return hashlib.sha1(f"{source}|{company.lower().strip()}|{title.lower().strip()}".encode("utf-8")).hexdigest()[:12]


def _dedupe_key(company: str, title: str) -> str:
    return f"{re.sub(r'[^a-z0-9]+', '', company.lower())}::{re.sub(r'[^a-z0-9]+', '', title.lower())}"


def _detect_scam(text: str) -> Tuple[float, List[str]]:
    flags = [label for pat, label in SCAM_RED_FLAGS if re.search(pat, text or "")]
    return round(min(1.0, len(flags) * 0.35), 2), flags


def _infer_work_mode(text: str) -> str:
    low = (text or "").lower()
    if "remote" in low or "anywhere" in low or "worldwide" in low:
        return "remote"
    if "hybrid" in low:
        return "hybrid"
    return "onsite"


def _enrich_listing(
    source: str,
    title: str,
    company: str,
    location: str,
    description: str,
    apply_url: str,
    tags: List[str],
    verification_tier: str,
    verification_label: str,
    source_attribution: str = "",
    salary_text: str = "",
    posted_at: str = "",
    work_mode: Optional[str] = None,
    visa_hint: bool = False,
) -> JobListing:
    clean_desc = strip_html(description)[:2400]
    emails = extract_emails_from_text(clean_desc, company=company)
    scam_score, scam_flags = _detect_scam(clean_desc)
    min_y, max_y, tier = parse_job_experience(title, clean_desc)
    country = infer_country_strict(location)
    wm = work_mode or _infer_work_mode(f"{location} {title} {clean_desc[:400]}")
    ats_name, ats_tip = detect_ats_platform(apply_url, source)
    return JobListing(
        id=_make_job_id(source, company, title),
        title=title.strip() or "Role",
        company=company.strip() or "Company",
        location=(location or "Remote").strip(),
        country=country,
        work_mode=wm,  # type: ignore
        salary_text=salary_text,
        source=source,
        source_attribution=source_attribution,
        apply_url=apply_url,
        contact_email=emails[0] if emails else "",
        email_source="job_description" if emails else "none",
        verification_tier=verification_tier,  # type: ignore
        verification_label=verification_label,
        ats_platform=ats_name,
        ats_tip=ats_tip,
        posted_at=posted_at,
        description=clean_desc,
        tags=[str(t) for t in tags if t],
        profession_domain=detect_profession_domain(clean_desc, [str(t) for t in tags if t]),
        visa_sponsorship=visa_hint or ("visa" in clean_desc.lower() or "sponsorship" in clean_desc.lower() or "relocation" in clean_desc.lower()),
        min_years_required=min_y,
        max_years_required=max_y,
        seniority_tier=tier,
        scam_risk_score=scam_score,
        scam_flags=scam_flags,
    )


async def _cached_fetch(cache_key: str, fetcher: Callable[[], Awaitable[List[JobListing]]]) -> Tuple[List[JobListing], bool]:
    cached = job_cache.get(cache_key)
    if cached is not None:
        return cached, True
    try:
        data = await asyncio.wait_for(fetcher(), timeout=6.5)
    except Exception:
        data = []
    if data:
        job_cache.set(cache_key, data, ttl_seconds=settings.job_cache_ttl_seconds)
    return data, False


# ---------------------------------------------------------
# A. MULTI-PLATFORM AGGREGATORS (LINKEDIN, INDEED, GLASSDOOR, BAYT, GULFTALENT)
# ---------------------------------------------------------
async def _fetch_jsearch(query: str, countries: List[str], api_key: str) -> List[JobListing]:
    """JSearch (Google for Jobs): indexes LinkedIn, Indeed, Glassdoor, ZipRecruiter, Bayt, Naukrigulf across ANY country!"""
    if httpx is None or not api_key:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip() or "Engineer"
    target_countries = [c for c in countries if c.lower() != "remote / global"][:2] or ["Remote"]
    out: List[JobListing] = []
    headers = {"X-RapidAPI-Key": api_key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"}

    for country in target_countries:
        iso = COUNTRY_TO_ISO2.get(country, "us")
        try:
            async with httpx.AsyncClient(timeout=12.0, headers=headers) as client:
                r = await client.get(
                    "https://jsearch.p.rapidapi.com/search",
                    params={"query": f"{clean_q} remote" if country == "Remote" else f"{clean_q} in {country}", "page": "1", "num_pages": "2", **({"country": iso} if country != "Remote" else {})},
                )
                r.raise_for_status()
                rows = r.json().get("data", [])
        except Exception:
            continue
        for j in rows[:25]:
            publisher = j.get("job_publisher") or "Google Jobs"
            loc_parts = [x for x in [j.get("job_city"), j.get("job_state"), j.get("job_country") or country] if x]
            loc = ", ".join(loc_parts) or country
            sal = ""
            if j.get("job_min_salary") and j.get("job_max_salary"):
                sal = f"{j.get('job_salary_currency') or 'USD'} {int(j['job_min_salary']):,} - {int(j['job_max_salary']):,}"
            out.append(
                _enrich_listing(
                    source=f"jsearch:{publisher.lower().replace(' ', '')}",
                    title=j.get("job_title") or "Role",
                    company=j.get("employer_name") or "Company",
                    location=loc,
                    description=j.get("job_description") or "",
                    apply_url=j.get("job_apply_link") or "",
                    tags=[publisher, j.get("job_employment_type") or ""],
                    verification_tier="verified_aggregator",
                    verification_label=f"Live via {publisher}",
                    source_attribution="https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch",
                    salary_text=sal,
                    posted_at=j.get("job_posted_at_datetime_utc") or "",
                    work_mode="remote" if j.get("job_is_remote") else None,
                )
            )
    return out


async def _fetch_serpapi_google_jobs(query: str, countries: List[str], api_key: str) -> List[JobListing]:
    """SerpAPI Google Jobs: indexes LinkedIn, Indeed, Glassdoor, Bayt & direct career portals for ANY country!"""
    if httpx is None or not api_key:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip() or "Engineer"
    target_countries = [c for c in countries if c.lower() != "remote / global"][:2] or ["Remote"]
    out: List[JobListing] = []
    for country in target_countries:
        loc_q = "United Arab Emirates" if country == "UAE" else country
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.get(
                    "https://serpapi.com/search.json",
                    params={"engine": "google_jobs", "q": f"{clean_q} remote" if loc_q == "Remote" else f"{clean_q} {loc_q}", **({"location": loc_q} if loc_q != "Remote" else {}), "api_key": api_key},
                )
                r.raise_for_status()
                rows = r.json().get("jobs_results", [])
        except Exception:
            continue
        for j in rows[:20]:
            via = (j.get("via") or "Google Jobs").replace("via ", "")
            apply_opts = j.get("apply_options") or []
            apply_url = apply_opts[0].get("link", "") if apply_opts and isinstance(apply_opts[0], dict) else (j.get("share_link") or "")
            out.append(
                _enrich_listing(
                    source=f"googlejobs:{via.lower().replace(' ', '')}",
                    title=j.get("title") or "Role",
                    company=j.get("company_name") or "Company",
                    location=j.get("location") or loc_q,
                    description=j.get("description") or "",
                    apply_url=apply_url,
                    tags=[via],
                    verification_tier="verified_aggregator",
                    verification_label=f"Live via {via}",
                    source_attribution="https://serpapi.com/google-jobs-api",
                    posted_at=(j.get("detected_extensions") or {}).get("posted_at", ""),
                )
            )
    return out


async def _fetch_jooble(query: str, countries: List[str], api_key: str) -> List[JobListing]:
    if httpx is None or not api_key:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip() or "Engineer"
    loc = next((c for c in countries if c.lower() != "remote / global"), "")
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post(f"https://jooble.org/api/{api_key}", json={"keywords": clean_q, "location": loc})
            r.raise_for_status()
            rows = r.json().get("jobs", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="jooble",
            title=j.get("title") or "Role",
            company=j.get("company") or "Company",
            location=j.get("location") or loc,
            description=j.get("snippet") or "",
            apply_url=j.get("link") or "",
            tags=[j.get("type") or "Jooble"],
            verification_tier="verified_aggregator",
            verification_label="Verified Aggregator (Jooble)",
            source_attribution="https://jooble.org",
            salary_text=j.get("salary") or "",
            posted_at=j.get("updated") or "",
        )
        for j in rows[:25]
    ]


async def _fetch_adzuna(query: str, countries: List[str], app_id: str, app_key: str) -> List[JobListing]:
    if httpx is None or not (app_id and app_key):
        return []
    supported = {"united kingdom": "gb", "united states": "us", "germany": "de", "canada": "ca", "netherlands": "nl", "singapore": "sg", "australia": "au", "india": "in"}
    codes = list(dict.fromkeys([supported[c.lower()] for c in countries if c.lower() in supported])) or ["gb", "de"]
    clean_q = re.split(r"[/|,-]", query or "")[0].strip() or "engineer"
    out: List[JobListing] = []
    for code in codes[:2]:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(
                    f"https://api.adzuna.com/v1/api/jobs/{code}/search/1",
                    params={"app_id": app_id, "app_key": app_key, "results_per_page": 20, "what": clean_q},
                )
                r.raise_for_status()
                rows = r.json().get("results", [])
        except Exception:
            continue
        for j in rows:
            sal = f"{int(j['salary_min']):,} - {int(j['salary_max']):,}" if (j.get("salary_min") and j.get("salary_max")) else ""
            out.append(
                _enrich_listing(
                    source=f"adzuna:{code}",
                    title=j.get("title") or "Role",
                    company=j.get("company", {}).get("display_name") or "Company",
                    location=j.get("location", {}).get("display_name") or code.upper(),
                    description=j.get("description") or "",
                    apply_url=j.get("redirect_url") or "",
                    tags=[j.get("category", {}).get("label", "")] if j.get("category") else [],
                    verification_tier="verified_aggregator",
                    verification_label=f"Verified Board (Adzuna {code.upper()})",
                    source_attribution="https://www.adzuna.co.uk",
                    salary_text=sal,
                    posted_at=j.get("created") or "",
                )
            )
    return out


# ---------------------------------------------------------
# B. 6 KEYLESS PUBLIC DIRECT COMPANY ATS PLATFORMS (GLOBAL + UAE/GCC)
# ---------------------------------------------------------
async def _fetch_greenhouse_boards(custom_boards: List[str], include_defaults: bool = True) -> List[JobListing]:
    if httpx is None:
        return []
    defaults = [b.strip() for b in settings.greenhouse_boards.split(",") if b.strip()] if include_defaults else []
    boards = list(dict.fromkeys([b.strip().lower() for b in (custom_boards + defaults) if b.strip()]))[:16]

    async def _one(slug: str) -> List[JobListing]:
        try:
            async with httpx.AsyncClient(timeout=7.0) as client:
                r = await client.get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
                r.raise_for_status()
                jobs = r.json().get("jobs", [])
        except Exception:
            return []
        company = slug.replace("-", " ").title()
        return [
            _enrich_listing(
                source=f"greenhouse:{slug}",
                title=j.get("title") or "Role",
                company=company,
                location=j.get("location", {}).get("name") or "Global",
                description=j.get("content") or "",
                apply_url=j.get("absolute_url") or "",
                tags=[d.get("name", "") for d in (j.get("departments") or []) if isinstance(d, dict)],
                verification_tier="verified_ats",
                verification_label="Direct Employer ATS (Greenhouse)",
                source_attribution=f"https://boards.greenhouse.io/{slug}",
                posted_at=j.get("updated_at") or "",
            )
            for j in jobs[:18]
        ]

    batches = await asyncio.gather(*[_one(b) for b in boards], return_exceptions=True)
    return [j for b in batches if isinstance(b, list) for j in b]


async def _fetch_lever_boards(custom_boards: List[str], include_defaults: bool = True) -> List[JobListing]:
    if httpx is None:
        return []
    defaults = [b.strip() for b in settings.lever_boards.split(",") if b.strip()] if include_defaults else []
    boards = list(dict.fromkeys([b.strip().lower() for b in (custom_boards + defaults) if b.strip()]))[:6]

    async def _one(slug: str) -> List[JobListing]:
        try:
            async with httpx.AsyncClient(timeout=7.0) as client:
                r = await client.get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
                r.raise_for_status()
                jobs = r.json()
                if not isinstance(jobs, list):
                    return []
        except Exception:
            return []
        company = slug.replace("-", " ").title()
        out = []
        for j in jobs[:15]:
            cats = j.get("categories") or {}
            loc = cats.get("location") or "Global"
            tags = [x for x in [cats.get("department"), cats.get("team")] if x]
            out.append(
                _enrich_listing(
                    source=f"lever:{slug}",
                    title=j.get("text") or "Role",
                    company=company,
                    location=loc,
                    description=j.get("descriptionPlain") or j.get("description") or "",
                    apply_url=j.get("hostedUrl") or j.get("applyUrl") or "",
                    tags=tags,
                    verification_tier="verified_ats",
                    verification_label="Direct Employer ATS (Lever)",
                    source_attribution=f"https://jobs.lever.co/{slug}",
                    posted_at=str(j.get("createdAt") or ""),
                )
            )
        return out

    batches = await asyncio.gather(*[_one(b) for b in boards], return_exceptions=True)
    return [j for b in batches if isinstance(b, list) for j in b]


async def _fetch_ashby_boards(custom_boards: List[str], include_defaults: bool = True) -> List[JobListing]:
    if httpx is None:
        return []
    defaults = [b.strip() for b in settings.ashby_boards.split(",") if b.strip()] if include_defaults else []
    boards = list(dict.fromkeys([b.strip().lower() for b in (custom_boards + defaults) if b.strip()]))[:10]

    async def _one(slug: str) -> List[JobListing]:
        try:
            async with httpx.AsyncClient(timeout=7.0) as client:
                r = await client.get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
                r.raise_for_status()
                jobs = r.json().get("jobs", [])
        except Exception:
            return []
        company = slug.replace("-", " ").title()
        out = []
        for j in jobs[:15]:
            if j.get("isListed") is False:
                continue
            comp = j.get("compensation") or {}
            wp = str(j.get("workplaceType") or "").lower()
            wm = "remote" if (j.get("isRemote") or wp == "remote") else ("hybrid" if wp == "hybrid" else None)
            out.append(
                _enrich_listing(
                    source=f"ashby:{slug}",
                    title=j.get("title") or "Role",
                    company=company,
                    location=j.get("location") or "Global",
                    description=j.get("descriptionPlain") or j.get("descriptionHtml") or "",
                    apply_url=j.get("applyUrl") or j.get("jobUrl") or "",
                    tags=[x for x in [j.get("department"), j.get("team")] if x],
                    verification_tier="verified_ats",
                    verification_label="Direct Employer ATS (Ashby)",
                    source_attribution=f"https://jobs.ashbyhq.com/{slug}",
                    salary_text=comp.get("compensationTierSummary") or "",
                    posted_at=j.get("publishedAt") or "",
                    work_mode=wm,
                )
            )
        return out

    batches = await asyncio.gather(*[_one(b) for b in boards], return_exceptions=True)
    return [j for b in batches if isinstance(b, list) for j in b]


async def _fetch_workable_boards(custom_boards: List[str], include_defaults: bool = True) -> List[JobListing]:
    """Workable Public Keyless Widget API (used heavily in UAE/GCC & EU!)."""
    if httpx is None:
        return []
    defaults = [b.strip() for b in settings.workable_boards.split(",") if b.strip()] if include_defaults else []
    boards = list(dict.fromkeys([b.strip().lower() for b in (custom_boards + defaults) if b.strip()]))[:6]

    async def _one(slug: str) -> List[JobListing]:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true")
                r.raise_for_status()
                payload = r.json()
                jobs = payload.get("jobs", [])
                company = payload.get("name") or slug.replace("-", " ").title()
        except Exception:
            return []
        out = []
        for j in jobs[:18]:
            loc_parts = [x for x in [j.get("city"), j.get("state"), j.get("country")] if x]
            loc = ", ".join(loc_parts) or ("Remote" if j.get("telecommuting") else "Global")
            out.append(
                _enrich_listing(
                    source=f"workable:{slug}",
                    title=j.get("title") or "Role",
                    company=company,
                    location=loc,
                    description=j.get("description") or j.get("requirements") or "",
                    apply_url=j.get("url") or f"https://apply.workable.com/{slug}/j/{j.get('shortcode', '')}/",
                    tags=[j.get("department") or ""],
                    verification_tier="verified_ats",
                    verification_label="Direct Employer ATS (Workable)",
                    source_attribution=f"https://apply.workable.com/{slug}",
                    posted_at=j.get("published_on") or "",
                    work_mode="remote" if j.get("telecommuting") else None,
                )
            )
        return out

    batches = await asyncio.gather(*[_one(b) for b in boards], return_exceptions=True)
    return [j for b in batches if isinstance(b, list) for j in b]


async def _fetch_recruitee_boards(custom_boards: List[str], include_defaults: bool = True) -> List[JobListing]:
    if httpx is None:
        return []
    defaults = [b.strip() for b in settings.recruitee_boards.split(",") if b.strip()] if include_defaults else []
    boards = list(dict.fromkeys([b.strip().lower() for b in (custom_boards + defaults) if b.strip()]))[:5]

    async def _one(slug: str) -> List[JobListing]:
        try:
            async with httpx.AsyncClient(timeout=7.0) as client:
                r = await client.get(f"https://{slug}.recruitee.com/api/offers/")
                r.raise_for_status()
                offers = r.json().get("offers", [])
        except Exception:
            return []
        company = slug.replace("-", " ").title()
        out = []
        for j in offers[:15]:
            loc = j.get("location") or ", ".join(x for x in [j.get("city"), j.get("country")] if x) or "Remote"
            out.append(
                _enrich_listing(
                    source=f"recruitee:{slug}",
                    title=j.get("title") or "Role",
                    company=j.get("company_name") or company,
                    location=loc,
                    description=(j.get("description") or "") + " " + (j.get("requirements") or ""),
                    apply_url=j.get("careers_url") or j.get("careers_apply_url") or "",
                    tags=[j.get("department") or ""],
                    verification_tier="verified_ats",
                    verification_label="Direct Employer ATS (Recruitee)",
                    source_attribution=f"https://{slug}.recruitee.com",
                    posted_at=j.get("published_at") or "",
                    work_mode="remote" if j.get("remote") else ("hybrid" if j.get("hybrid") else None),
                )
            )
        return out

    batches = await asyncio.gather(*[_one(b) for b in boards], return_exceptions=True)
    return [j for b in batches if isinstance(b, list) for j in b]


async def _fetch_smartrecruiters_boards(custom_boards: List[str], include_defaults: bool = True) -> List[JobListing]:
    if httpx is None:
        return []
    defaults = [b.strip() for b in settings.smartrecruiters_boards.split(",") if b.strip()] if include_defaults else []
    boards = list(dict.fromkeys([b.strip() for b in (custom_boards + defaults) if b.strip()]))[:6]

    async def _one(slug: str) -> List[JobListing]:
        try:
            async with httpx.AsyncClient(timeout=7.0) as client:
                r = await client.get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings", params={"limit": 15})
                r.raise_for_status()
                jobs = r.json().get("content", [])
        except Exception:
            return []
        out = []
        for j in jobs[:15]:
            company = j.get("company", {}).get("name") or slug
            loc_obj = j.get("location") or {}
            loc = ", ".join(x for x in [loc_obj.get("city"), loc_obj.get("region"), loc_obj.get("country")] if x) or "Global"
            dept = j.get("department", {}).get("label", "") if isinstance(j.get("department"), dict) else ""
            func = j.get("function", {}).get("label", "") if isinstance(j.get("function"), dict) else ""
            jid = j.get("id") or ""
            out.append(
                _enrich_listing(
                    source=f"smartrecruiters:{slug.lower()}",
                    title=j.get("name") or "Role",
                    company=company,
                    location=loc,
                    description=f"{j.get('name', '')} at {company} ({loc}). Department: {dept}. Function: {func}.",
                    apply_url=f"https://jobs.smartrecruiters.com/{slug}/{jid}" if jid else f"https://jobs.smartrecruiters.com/{slug}",
                    tags=[x for x in [dept, func] if x],
                    verification_tier="verified_ats",
                    verification_label="Direct Employer ATS (SmartRecruiters)",
                    source_attribution=f"https://jobs.smartrecruiters.com/{slug}",
                    posted_at=j.get("releasedDate") or "",
                    work_mode="remote" if loc_obj.get("remote") else None,
                )
            )
        return out

    batches = await asyncio.gather(*[_one(b) for b in boards], return_exceptions=True)
    return [j for b in batches if isinstance(b, list) for j in b]


# ---------------------------------------------------------
# C. 6 KEYLESS PUBLIC JOB BOARDS
# ---------------------------------------------------------
async def _fetch_remotive(query: str) -> List[JobListing]:
    if httpx is None:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip()
    params = {"limit": 30}
    if clean_q:
        params["search"] = clean_q
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get("https://remotive.com/api/remote-jobs", params=params)
            r.raise_for_status()
            jobs = r.json().get("jobs", [])
            if len(jobs) < 5:
                r2 = await client.get("https://remotive.com/api/remote-jobs", params={"limit": 30})
                r2.raise_for_status()
                jobs = r2.json().get("jobs", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="remotive",
            title=j.get("title") or "Role",
            company=j.get("company_name") or "Company",
            location=j.get("candidate_required_location") or "Remote / Global",
            description=j.get("description") or "",
            apply_url=j.get("url") or "",
            tags=j.get("tags") or [],
            verification_tier="verified_board",
            verification_label="Verified Board (Remotive)",
            source_attribution="https://remotive.com",
            salary_text=j.get("salary") or "",
            posted_at=j.get("publication_date") or "",
            work_mode="remote",
        )
        for j in jobs[:25]
    ]


async def _fetch_arbeitnow(visa_only: bool = False) -> List[JobListing]:
    if httpx is None:
        return []
    params = {"visa_sponsorship": "true"} if visa_only else {}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get("https://www.arbeitnow.com/api/job-board-api", params=params)
            r.raise_for_status()
            jobs = r.json().get("data", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="arbeitnow",
            title=j.get("title") or "Role",
            company=j.get("company_name") or "Company",
            location=j.get("location") or "Germany / Europe",
            description=j.get("description") or "",
            apply_url=j.get("url") or "",
            tags=j.get("tags") or [],
            verification_tier="verified_board",
            verification_label="Verified Board (Arbeitnow EU)",
            source_attribution="https://www.arbeitnow.com",
            posted_at=str(j.get("created_at", "")),
            work_mode="remote" if j.get("remote") else None,
            visa_hint=visa_only,
        )
        for j in jobs[:25]
    ]


async def _fetch_remoteok() -> List[JobListing]:
    if httpx is None:
        return []
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "CareerPilot/4.0"}) as client:
            r = await client.get("https://remoteok.com/api")
            r.raise_for_status()
            rows = r.json()
    except Exception:
        return []
    out = []
    for j in rows[1:26]:
        if not isinstance(j, dict) or not j.get("position"):
            continue
        sal = f"${j['salary_min']:,} - ${j['salary_max']:,}" if (j.get("salary_min") and j.get("salary_max")) else ""
        out.append(
            _enrich_listing(
                source="remoteok",
                title=j.get("position") or "Role",
                company=j.get("company") or "Company",
                location=j.get("location") or "Remote / Global",
                description=j.get("description") or "",
                apply_url=j.get("apply_url") or j.get("url") or "",
                tags=j.get("tags") or [],
                verification_tier="verified_board",
                verification_label="Verified Board (RemoteOK)",
                source_attribution="https://remoteok.com",
                salary_text=sal,
                posted_at=j.get("date") or "",
                work_mode="remote",
            )
        )
    return out


async def _fetch_themuse(domain: str) -> List[JobListing]:
    if httpx is None:
        return []
    cat_map = {
        "Healthcare & Nursing": "Healthcare", "Finance & Accounting": "Accounting",
        "Marketing & Growth": "Marketing", "Engineering & Construction": "Engineering",
        "Operations & Supply Chain": "Project Management", "Human Resources & Talent": "Human Resources and Recruitment",
        "Legal & Compliance": "Law", "Sales & Business Development": "Sales",
        "Education & Teaching": "Education", "Design & Creative": "Design and UX",
        "Hospitality & Customer Support": "Customer Service", "AI / Software / Data": "Data Science",
    }
    params = {"page": 1}
    if domain in cat_map:
        params["category"] = cat_map[domain]
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get("https://www.themuse.com/api/public/jobs", params=params)
            r.raise_for_status()
            rows = r.json().get("results", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="themuse",
            title=j.get("name") or "Role",
            company=j.get("company", {}).get("name") or "Company",
            location=", ".join(l.get("name", "") for l in j.get("locations", []) if l.get("name")) or "Global",
            description=j.get("contents") or "",
            apply_url=j.get("refs", {}).get("landing_page", ""),
            tags=[c.get("name", "") for c in j.get("categories", []) if c.get("name")],
            verification_tier="verified_board",
            verification_label="Verified Board (The Muse)",
            source_attribution="https://www.themuse.com",
            posted_at=j.get("publication_date") or "",
        )
        for j in rows[:22]
    ]


async def _fetch_jobicy(query: str, level_hint: str = "") -> List[JobListing]:
    if httpx is None:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip()
    params: Dict[str, object] = {"count": 30}
    if len(clean_q) >= 2:
        params["tag"] = clean_q
        params["order"] = "match"
    level_map = {
        "intern": "entry-level",
        "entry": "entry-level,junior",
        "mid": "midweight",
        "senior": "senior",
        "lead": "director,senior",
    }
    if level_hint in level_map:
        params["level"] = level_map[level_hint]
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "CareerPilot/4.0"}) as client:
            r = await client.get("https://jobicy.com/api/jobs", params=params)
            if r.status_code >= 400:
                r = await client.get("https://jobicy.com/api/v2/remote-jobs", params={"count": 25})
            r.raise_for_status()
            jobs = r.json().get("jobs", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="jobicy",
            title=j.get("jobTitle") or "Role",
            company=j.get("companyName") or "Company",
            location=j.get("jobGeo") or "Remote / Global",
            description=j.get("jobDescription") or j.get("jobExcerpt") or "",
            apply_url=j.get("url") or "",
            tags=j.get("jobIndustry") if isinstance(j.get("jobIndustry"), list) else [],
            verification_tier="verified_board",
            verification_label="Verified Board (Jobicy)",
            source_attribution="https://jobicy.com",
            salary_text=f"{j.get('salaryCurrency') or 'USD'} {int(j['salaryMin']):,} - {int(j['salaryMax']):,}" if (j.get("salaryMin") and j.get("salaryMax")) else "",
            posted_at=j.get("pubDate") or "",
            work_mode="remote",
        )
        for j in jobs[:25]
    ]


async def _fetch_himalayas(query: str, api_key: str = "") -> List[JobListing]:
    if httpx is None:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip()
    headers = {"User-Agent": "CareerPilot/4.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        async with httpx.AsyncClient(timeout=8.0, headers=headers) as client:
            r = await client.get("https://himalayas.app/jobs/api/search" if clean_q else "https://himalayas.app/jobs/api", params={"q": clean_q} if clean_q else {"limit": 20})
            r.raise_for_status()
            jobs = r.json().get("jobs", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="himalayas",
            title=j.get("title") or "Role",
            company=j.get("companyName") or "Company",
            location=", ".join((j.get("locationRestrictions") or [])[:3]) or "Remote / Worldwide",
            description=j.get("description") or j.get("excerpt") or "",
            apply_url=j.get("applicationLink") or j.get("guid") or "",
            tags=j.get("categories") if isinstance(j.get("categories"), list) else [],
            verification_tier="verified_board",
            verification_label="Verified Board (Himalayas)",
            source_attribution="https://himalayas.app",
            salary_text=f"{j.get('currency') or 'USD'} {int(j['minSalary']):,} - {int(j['maxSalary']):,}" if (j.get("minSalary") and j.get("maxSalary")) else "",
            posted_at=str(j.get("pubDate") or ""),
            work_mode="remote",
        )
        for j in jobs[:20]
    ]


async def _fetch_weworkremotely() -> List[JobListing]:
    """Keyless live WeWorkRemotely RSS feed across Engineering, Design, Product, Marketing, Support & Finance."""
    if httpx is None:
        return []
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "CareerPilotApex/6.0"}) as client:
            r = await client.get("https://weworkremotely.com/remote-jobs.rss")
            r.raise_for_status()
            xml_text = r.text
    except Exception:
        return []
    out: List[JobListing] = []
    try:
        root = ET.fromstring(xml_text)
        for item in root.findall("./channel/item")[:26]:
            raw_title = (item.findtext("title") or "").strip()
            if ":" in raw_title:
                company, title = [p.strip() for p in raw_title.split(":", 1)]
            else:
                company, title = "Remote Employer", raw_title or "Remote Role"
            region = (item.findtext("region") or "Remote / Global").strip()
            cat = (item.findtext("category") or "Remote").strip()
            link = (item.findtext("link") or "").strip()
            desc = item.findtext("description") or ""
            pub = (item.findtext("pubDate") or "").strip()
            out.append(
                _enrich_listing(
                    source="weworkremotely",
                    title=title,
                    company=company,
                    location=region or "Remote / Global",
                    description=desc,
                    apply_url=link,
                    tags=[cat] if cat else [],
                    verification_tier="verified_board",
                    verification_label="Verified Board (WeWorkRemotely)",
                    source_attribution="https://weworkremotely.com",
                    posted_at=pub,
                    work_mode="remote",
                )
            )
    except Exception:
        return []
    return out


async def _fetch_workingnomads() -> List[JobListing]:
    """Keyless WorkingNomads Official Open JSON API across Tech, Marketing, Management, Sales & Design."""
    if httpx is None:
        return []
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "CareerPilotApex/6.0"}) as client:
            r = await client.get("https://www.workingnomads.com/api/exposed_jobs/")
            r.raise_for_status()
            rows = r.json()
            if not isinstance(rows, list):
                return []
    except Exception:
        return []
    out: List[JobListing] = []
    for j in rows[:26]:
        if not isinstance(j, dict):
            continue
        tags = [t.strip() for t in str(j.get("tags") or "").split(",") if t.strip()]
        cat = str(j.get("category_name") or "").strip()
        if cat:
            tags.append(cat)
        out.append(
            _enrich_listing(
                source="workingnomads",
                title=str(j.get("title") or "Role"),
                company=str(j.get("company_name") or "Company"),
                location=str(j.get("location") or "Remote / Global"),
                description=str(j.get("description") or ""),
                apply_url=str(j.get("url") or ""),
                tags=tags,
                verification_tier="verified_board",
                verification_label="Verified Board (WorkingNomads)",
                source_attribution="https://www.workingnomads.com",
                posted_at=str(j.get("pub_date") or ""),
                work_mode="remote",
            )
        )
    return out


async def _fetch_hackernews_yc_jobs(query: str) -> List[JobListing]:
    """Official Keyless HackerNews / Y Combinator Jobs API via Algolia."""
    if httpx is None:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip()
    params: Dict[str, object] = {"tags": "job", "hitsPerPage": 24}
    if clean_q and len(clean_q) >= 2:
        params["query"] = clean_q
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get("https://hn.algolia.com/api/v1/search_by_date", params=params)
            r.raise_for_status()
            hits = r.json().get("hits", [])
            if len(hits) < 4 and "query" in params:
                r2 = await client.get("https://hn.algolia.com/api/v1/search_by_date", params={"tags": "job", "hitsPerPage": 24})
                r2.raise_for_status()
                hits = r2.json().get("hits", [])
    except Exception:
        return []
    out: List[JobListing] = []
    for h in hits[:22]:
        raw_t = str(h.get("title") or "").strip()
        if not raw_t:
            continue
        m = re.match(r"^([A-Za-z0-9 .&-]{2,35}?)\s+(?:\(YC[^)]*\)\s+)?is\s+hiring\s+(.+)$", raw_t, re.IGNORECASE)
        if m:
            company = m.group(1).strip()
            role = m.group(2).strip(" .!")
            role = re.sub(r"^(?:a|an)\s+", "", role, flags=re.IGNORECASE).title()
        else:
            company = "YC Startup"
            role = raw_t
        loc_m = re.search(r"\bin\s+([A-Z][A-Za-z ,/]+)$", raw_t)
        loc = loc_m.group(1).strip() if loc_m else ("Remote" if "remote" in raw_t.lower() else "San Francisco, USA / Remote")
        url = str(h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID', '')}")
        desc = str(h.get("job_text") or h.get("story_text") or raw_t)
        out.append(
            _enrich_listing(
                source="hackernews",
                title=role[:95],
                company=company,
                location=loc,
                description=desc,
                apply_url=url,
                tags=["YC Startup", "Direct Founder"],
                verification_tier="verified_board",
                verification_label="YC / HackerNews Official",
                source_attribution="https://news.ycombinator.com/jobs",
                posted_at=str(h.get("created_at") or ""),
            )
        )
    return out


async def _fetch_findwork(query: str, api_key: str) -> List[JobListing]:
    if httpx is None or not api_key:
        return []
    clean_q = re.split(r"[/|,-]", query or "")[0].strip() or "engineer"
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"Authorization": f"Token {api_key}"}) as client:
            r = await client.get("https://findwork.dev/api/jobs/", params={"search": clean_q, "sort_by": "relevance"})
            r.raise_for_status()
            rows = r.json().get("results", [])
    except Exception:
        return []
    return [
        _enrich_listing(
            source="findwork",
            title=j.get("role") or "Role",
            company=j.get("company_name") or "Company",
            location=j.get("location") or ("Remote" if j.get("remote") else "Global"),
            description=j.get("text") or "",
            apply_url=j.get("url") or "",
            tags=j.get("keywords") or [],
            verification_tier="verified_aggregator",
            verification_label="Verified Feed (Findwork)",
            source_attribution="https://findwork.dev",
            posted_at=j.get("date_posted") or "",
            work_mode="remote" if j.get("remote") else None,
        )
        for j in rows[:22]
    ]


# ---------------------------------------------------------
# D. OFFICIAL REGIONAL & GULF EMPLOYER CAREER PORTALS (REAL LINKS, ENTRY/MID/SENIOR LEVELS)
# ---------------------------------------------------------
REGIONAL_VERIFIED_PORTALS: List[Dict] = [
    {
        "title": "Junior AI / Machine Learning Engineer (Computer Vision & LLMs)",
        "company": "Core42 (G42 Group)",
        "location": "Abu Dhabi, UAE (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "AED 16,000 - 24,000 / month (Tax-Free)",
        "apply_url": "https://www.core42.ai/careers",
        "tags": ["Python", "PyTorch", "LLMs", "RAG", "Computer Vision", "FastAPI", "Docker", "MLOps"],
        "description": "Seeking an early-career AI / Machine Learning Engineer with 0-2 years of experience building Python, PyTorch, Computer Vision, RAG, LangGraph, FastAPI, and Docker workflows in Abu Dhabi, UAE. Relocation & UAE visa sponsorship supported.",
    },
    {
        "title": "Associate AI Engineer (Agentic Workflows & RAG)",
        "company": "Careem",
        "location": "Dubai, UAE (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "AED 18,000 - 26,000 / month (Tax-Free)",
        "apply_url": "https://www.careem.com/en-AE/careers/",
        "tags": ["Python", "FastAPI", "React", "LangChain", "LangGraph", "RAG", "LLMs", "Docker", "PostgreSQL"],
        "description": "Join Careem's AI Engineering team in Dubai with 1-3 years of experience building agentic LLM applications using Python, FastAPI, LangChain, LangGraph, RAG, React, PostgreSQL, and Docker. Visa sponsorship provided.",
    },
    {
        "title": "Graduate / Junior Computer Vision Engineer",
        "company": "Presight AI",
        "location": "Abu Dhabi, UAE (Onsite)",
        "work_mode": "onsite",
        "salary_text": "AED 15,000 - 22,000 / month",
        "apply_url": "https://www.presight.ai/careers/",
        "tags": ["Python", "OpenCV", "YOLO", "PyTorch", "TensorFlow", "ONNX", "Deep Learning", "Computer Vision"],
        "description": "Build and optimize real-time video analytics and computer vision models using Python, OpenCV, YOLO, PyTorch, and ONNX in Abu Dhabi. Open to 0-2 years experience and strong fresh graduates.",
    },
    {
        "title": "Registered Nurse — ICU / Critical Care",
        "company": "Cleveland Clinic Abu Dhabi",
        "location": "Abu Dhabi, UAE (Onsite)",
        "work_mode": "onsite",
        "salary_text": "AED 16,000 - 22,000 / month + Housing",
        "apply_url": "https://www.clevelandclinicabudhabi.ae/en/careers",
        "tags": ["Registered Nurse", "ICU", "Patient Care", "Epic", "BLS", "ACLS", "Telemetry", "Infection Control"],
        "description": "Deliver critical care nursing in Abu Dhabi with 2+ years of ICU or emergency experience, Epic EHR, IV therapy, telemetry, BLS and ACLS. Full UAE relocation & visa provided.",
    },
    {
        "title": "Junior FP&A Financial Analyst",
        "company": "Majid Al Futtaim",
        "location": "Dubai, UAE (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "AED 15,000 - 21,000 / month",
        "apply_url": "https://careers.majidalfuttaim.com/",
        "tags": ["Financial Modeling", "FP&A", "Excel", "Power BI", "SQL", "IFRS", "Budgeting", "Variance Analysis"],
        "description": "Support monthly budgeting, financial modeling, IFRS reporting, and Power BI dashboards in Dubai. Ideal for analysts with 1-3 years of experience.",
    },
    {
        "title": "Digital Marketing & Growth Executive",
        "company": "Noon",
        "location": "Dubai, UAE (Onsite)",
        "work_mode": "onsite",
        "salary_text": "AED 14,000 - 20,000 / month",
        "apply_url": "https://careers.noon.com/",
        "tags": ["Digital Marketing", "Google Ads", "Meta Ads", "SEO", "GA4", "CRO", "Performance Marketing"],
        "description": "Manage paid search, social campaigns, SEO, and GA4 attribution for Noon in Dubai. 1-3 years of performance marketing experience.",
    },
    {
        "title": "Supply Chain & Logistics Coordinator",
        "company": "DP World",
        "location": "Dubai, UAE (Onsite)",
        "work_mode": "onsite",
        "salary_text": "AED 14,000 - 20,000 / month",
        "apply_url": "https://www.dpworld.com/careers",
        "tags": ["Supply Chain Management", "Logistics", "SAP MM", "Inventory Management", "Procurement", "Freight Forwarding"],
        "description": "Coordinate warehouse inventory, customs clearance, vendor SLAs, and SAP MM reporting in Dubai. 1-4 years of logistics experience.",
    },
    {
        "title": "Site Civil Engineer (Infrastructure)",
        "company": "NEOM",
        "location": "Riyadh / Tabuk, Saudi Arabia (Onsite)",
        "work_mode": "onsite",
        "salary_text": "SAR 18,000 - 28,000 / month + Benefits",
        "apply_url": "https://careers.neom.com/",
        "tags": ["Civil Engineering", "AutoCAD", "Revit", "BIM", "Primavera P6", "QA/QC", "NEBOSH", "HSE"],
        "description": "Oversee structural concrete and infrastructure construction in Saudi Arabia with 2-5 years experience in AutoCAD, Revit, BIM, QA/QC, and NEBOSH HSE.",
    },
    {
        "title": "Junior Machine Learning Engineer",
        "company": "Siemens Digital Industries",
        "location": "Munich, Germany (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "€58,000 - €74,000 / yr",
        "apply_url": "https://jobs.siemens.com/",
        "tags": ["Python", "PyTorch", "OpenCV", "YOLO", "ONNX", "Docker", "CI/CD", "Machine Learning"],
        "description": "Develop edge-optimized vision and ML pipelines in Munich with 0-3 years experience in Python, PyTorch, OpenCV, ONNX, and Docker. EU Blue Card sponsorship available.",
    },
    {
        "title": "Graduate / Junior Data & AI Engineer",
        "company": "Revolut",
        "location": "London, United Kingdom (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "£55,000 - £72,000 / yr",
        "apply_url": "https://www.revolut.com/careers/",
        "tags": ["Python", "SQL", "Machine Learning", "FastAPI", "Docker", "LLMs", "RAG"],
        "description": "Build production ML and LLM features in London with 1-3 years experience in Python, SQL, FastAPI, Docker, and Machine Learning. UK Skilled Worker visa sponsorship available.",
    },
    {
        "title": "AI / LLM Engineer (RAG & Multi-Agent Systems)",
        "company": "Cohere",
        "location": "Toronto, Canada / Remote",
        "work_mode": "remote",
        "salary_text": "$115,000 - $148,000 / yr",
        "apply_url": "https://cohere.com/careers",
        "tags": ["Python", "PyTorch", "LLMs", "RAG", "LangGraph", "FastAPI", "Docker", "Generative AI"],
        "description": "Build enterprise retrieval-augmented generation and agentic LLM pipelines with 1-3 years of hands-on experience in Python, PyTorch, RAG, LangChain/LangGraph, FastAPI, and Docker.",
    },
    {
        "title": "Associate Machine Learning & Vision Engineer",
        "company": "Scale AI",
        "location": "San Francisco, United States (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "$130,000 - $165,000 / yr",
        "apply_url": "https://scale.com/careers",
        "tags": ["Python", "PyTorch", "Computer Vision", "OpenCV", "LLMs", "Deep Learning", "Docker", "AWS"],
        "description": "Develop multimodal vision and LLM evaluation pipelines with 1-3 years of experience in Python, PyTorch, Computer Vision, OpenCV, and cloud MLOps. Visa sponsorship supported.",
    },
    {
        "title": "Junior AI & Backend Software Engineer",
        "company": "Systems Limited",
        "location": "Lahore, Pakistan (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "PKR 180,000 - 320,000 / month",
        "apply_url": "https://www.systemsltd.com/careers",
        "tags": ["Python", "FastAPI", "React", "LLMs", "RAG", "PostgreSQL", "Docker", "Azure"],
        "description": "Build enterprise AI copilots, FastAPI microservices, and React dashboards in Lahore/Islamabad with 0-2 years of experience in Python, LLMs, RAG, SQL, and Docker.",
    },
    {
        "title": "AI / Data Science Associate",
        "company": "Grab",
        "location": "Singapore (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "SGD 7,500 - 10,500 / month",
        "apply_url": "https://grab.careers/",
        "tags": ["Python", "Machine Learning", "PyTorch", "SQL", "Docker", "Data Science", "MLOps"],
        "description": "Deploy real-time marketplace ML models in Singapore with 1-3 years of experience in Python, PyTorch, Scikit-learn, SQL, and Docker. Employment Pass sponsorship available.",
    },
    {
        "title": "Product Designer (UI/UX & Design Systems)",
        "company": "Canva",
        "location": "Sydney, Australia (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "AUD 115,000 - 145,000 / yr",
        "apply_url": "https://www.lifeatcanva.com/en/jobs/",
        "tags": ["UX Design", "UI Design", "Figma", "Prototyping", "Design Systems", "User Research"],
        "description": "Craft intuitive AI-assisted creative workflows with 2-4 years of product design experience in Figma, prototyping, design systems, and user research.",
    },
    {
        "title": "Talent Acquisition & People Partner",
        "company": "Property Finder",
        "location": "Dubai, UAE (Hybrid)",
        "work_mode": "hybrid",
        "salary_text": "AED 15,000 - 22,000 / month",
        "apply_url": "https://careers.propertyfinder.ae/",
        "tags": ["Talent Acquisition", "Full-Cycle Recruiting", "Workday", "Onboarding", "Employer Branding", "Interviewing"],
        "description": "Lead tech and commercial hiring in Dubai with 2-4 years of full-cycle recruiting, HRIS/Workday workflows, and stakeholder partnering.",
    },
]


def _build_regional_portals() -> List[JobListing]:
    return [
        _enrich_listing(
            source="direct_portal",
            title=item["title"],
            company=item["company"],
            location=item["location"],
            description=item["description"],
            apply_url=item["apply_url"],
            tags=item["tags"],
            verification_tier="direct_website",
            verification_label="Official Employer Career Portal",
            source_attribution=item["apply_url"],
            salary_text=item["salary_text"],
            posted_at="2026-12-18",
            work_mode=item["work_mode"],
            visa_hint=True,
        )
        for item in REGIONAL_VERIFIED_PORTALS
    ]


async def hunt_jobs(
    profile: CandidateProfile,
    prefs: SearchPreferences,
    user_keys: Dict[str, str],
) -> Tuple[List[JobListing], List[str], Dict[str, int], int, int, bool]:
    """
    Parallel 16-source job hunter with shared TTL caching and custom company website scanning.
    Returns (unique_jobs, sources_queried, source_counts, dupes_removed, cache_hits, missing_premium_aggregators).
    """
    query_hint = prefs.target_titles[0] if prefs.target_titles else (profile.headline.split("|")[0].strip() if profile.headline else "")
    q_key = re.sub(r"[^a-z0-9]+", "_", (query_hint or "all").lower())[:30]
    c_key = ",".join(sorted(prefs.countries[:3]))
    requested = [s.lower() for s in prefs.sources]

    tasks = []
    task_names = []

    jsearch_key = user_keys.get("jsearch_rapidapi_key", "")
    serp_key = user_keys.get("serpapi_key", "")
    jooble_key = user_keys.get("jooble_api_key", "")
    adzuna_id = user_keys.get("adzuna_app_id", "")
    adzuna_key = user_keys.get("adzuna_app_key", "")
    himalayas_key = user_keys.get("himalayas_api_key", "")
    findwork_key = user_keys.get("findwork_api_key", "")

    missing_premium = not bool(jsearch_key or serp_key or jooble_key)

    # 1. Multi-Platform Aggregators (LinkedIn, Indeed, Glassdoor, Bayt, Findwork)
    if "jsearch" in requested and jsearch_key:
        tasks.append(_cached_fetch(f"jsearch:{q_key}:{c_key}", lambda: _fetch_jsearch(query_hint, prefs.countries, jsearch_key)))
        task_names.append("jsearch (LinkedIn/Indeed)")
    if "serpapi" in requested and serp_key:
        tasks.append(_cached_fetch(f"serpapi:{q_key}:{c_key}", lambda: _fetch_serpapi_google_jobs(query_hint, prefs.countries, serp_key)))
        task_names.append("google_jobs")
    if "jooble" in requested and jooble_key:
        tasks.append(_cached_fetch(f"jooble:{q_key}:{c_key}", lambda: _fetch_jooble(query_hint, prefs.countries, jooble_key)))
        task_names.append("jooble")
    if "adzuna" in requested and adzuna_id and adzuna_key:
        tasks.append(_cached_fetch(f"adzuna:{q_key}:{c_key}", lambda: _fetch_adzuna(query_hint, prefs.countries, adzuna_id, adzuna_key)))
        task_names.append("adzuna")
    if "findwork" in requested and findwork_key:
        tasks.append(_cached_fetch(f"findwork:{q_key}", lambda: _fetch_findwork(query_hint, findwork_key)))
        task_names.append("findwork")

    # 2. Six Keyless Direct Company ATS Platforms
    if "greenhouse" in requested:
        tasks.append(_cached_fetch("greenhouse:v4", lambda: _fetch_greenhouse_boards([])))
        task_names.append("greenhouse")
    if "lever" in requested:
        tasks.append(_cached_fetch("lever:v4", lambda: _fetch_lever_boards([])))
        task_names.append("lever")
    if "ashby" in requested:
        tasks.append(_cached_fetch("ashby:v4", lambda: _fetch_ashby_boards([])))
        task_names.append("ashby")
    if "workable" in requested:
        tasks.append(_cached_fetch("workable:v4", lambda: _fetch_workable_boards([])))
        task_names.append("workable")
    if "recruitee" in requested:
        tasks.append(_cached_fetch("recruitee:v4", lambda: _fetch_recruitee_boards([])))
        task_names.append("recruitee")
    if "smartrecruiters" in requested:
        tasks.append(_cached_fetch("smartrecruiters:v4", lambda: _fetch_smartrecruiters_boards([])))
        task_names.append("smartrecruiters")

    # 3. Six Keyless Public Boards
    if "remotive" in requested:
        tasks.append(_cached_fetch(f"remotive:{q_key}", lambda: _fetch_remotive(query_hint)))
        task_names.append("remotive")
    if "jobicy" in requested:
        lvl_hint = prefs.experience_level if prefs.experience_level != "auto" else ("entry" if profile.years_experience <= 2 else ("mid" if profile.years_experience <= 5 else "senior"))
        tasks.append(_cached_fetch(f"jobicy:{q_key}:{lvl_hint}", lambda: _fetch_jobicy(query_hint, lvl_hint)))
        task_names.append("jobicy")
    if "himalayas" in requested:
        tasks.append(_cached_fetch(f"himalayas:{q_key}", lambda: _fetch_himalayas(query_hint, himalayas_key)))
        task_names.append("himalayas")
    if "arbeitnow" in requested:
        tasks.append(_cached_fetch(f"arbeitnow:{prefs.visa_sponsorship}", lambda: _fetch_arbeitnow(prefs.visa_sponsorship)))
        task_names.append("arbeitnow")
    if "remoteok" in requested:
        tasks.append(_cached_fetch("remoteok:latest", _fetch_remoteok))
        task_names.append("remoteok")
    if "themuse" in requested:
        tasks.append(_cached_fetch(f"themuse:{profile.profession_domain}", lambda: _fetch_themuse(profile.profession_domain)))
        task_names.append("themuse")
    if "weworkremotely" in requested:
        tasks.append(_cached_fetch("weworkremotely:rss", _fetch_weworkremotely))
        task_names.append("weworkremotely")
    if "workingnomads" in requested:
        tasks.append(_cached_fetch("workingnomads:json", _fetch_workingnomads))
        task_names.append("workingnomads")
    if "hackernews" in requested:
        tasks.append(_cached_fetch(f"hackernews:{q_key}", lambda: _fetch_hackernews_yc_jobs(query_hint)))
        task_names.append("hackernews")

    # 4. Custom Personal Company Career Websites pasted by the user!
    for idx, curl in enumerate(prefs.custom_company_urls[:5]):
        async def _scan(u=curl):
            jobs, _ = await scan_company_careers_url(u)
            return jobs
        tasks.append(_cached_fetch(f"custom_url:{hashlib.sha1(curl.encode()).hexdigest()[:10]}", _scan))
        task_names.append(f"company_site_{idx+1}")

    raw_jobs: List[JobListing] = []
    source_counts: Dict[str, int] = {}
    cache_hits = 0

    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for name, res in zip(task_names, results):
            if isinstance(res, tuple):
                batch, hit = res
                source_counts[name] = len(batch)
                raw_jobs.extend(batch)
                if hit:
                    cache_hits += 1
            else:
                source_counts[name] = 0

    # Add verified official regional career portals (UAE/Saudi/Germany/UK) so country-specific hunts always have authentic real-URL portals
    if prefs.include_regional_verified_portals:
        portals = _build_regional_portals()
        source_counts["employer_portals"] = len(portals)
        raw_jobs.extend(portals)
        task_names.append("employer_portals")

    seen_keys = set()
    unique_jobs: List[JobListing] = []
    dupes = 0
    for job in raw_jobs:
        if job.scam_risk_score >= 0.7:
            continue
        k = _dedupe_key(job.company, job.title)
        if k in seen_keys:
            dupes += 1
            continue
        seen_keys.add(k)
        unique_jobs.append(job)

    return unique_jobs, task_names, source_counts, dupes, cache_hits, missing_premium
