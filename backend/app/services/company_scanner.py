from __future__ import annotations
import hashlib
import json
import re
from typing import List, Tuple
from urllib.parse import urlparse
from ..models import JobListing
from .email_extractor import extract_emails_from_text
from .experience_engine import infer_country_strict, parse_job_experience
from .sanitizer import strip_html
from .skills import detect_profession_domain

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore


def _job_id(prefix: str, co: str, title: str) -> str:
    return hashlib.sha1(f"{prefix}|{co.lower()}|{title.lower()}".encode("utf-8")).hexdigest()[:12]


def _extract_json_ld_jobs(html_text: str, page_url: str, fallback_company: str) -> List[JobListing]:
    """Parse Schema.org JobPosting JSON-LD embedded on thousands of company career websites."""
    scripts = re.findall(r'''<script[^>]+type=["']application/ld\+json["'][^>]*>([\s\S]*?)</script>''', html_text, re.IGNORECASE)
    found: List[JobListing] = []
    for raw in scripts:
        try:
            data = json.loads(raw.strip())
        except Exception:
            continue
        nodes = []
        if isinstance(data, list):
            nodes = data
        elif isinstance(data, dict):
            if "@graph" in data and isinstance(data["@graph"], list):
                nodes = data["@graph"]
            else:
                nodes = [data]

        for node in nodes:
            if not isinstance(node, dict):
                continue
            typ = str(node.get("@type", ""))
            if "JobPosting" not in typ:
                continue
            title = str(node.get("title") or "").strip()
            if not title:
                continue
            org = node.get("hiringOrganization")
            company = org.get("name") if isinstance(org, dict) else (str(org) if org else fallback_company)
            company = (company or fallback_company).strip()
            desc = strip_html(str(node.get("description") or ""))[:2200]
            loc_node = node.get("jobLocation")
            loc_str = "Remote"
            if isinstance(loc_node, list) and loc_node:
                loc_node = loc_node[0]
            if isinstance(loc_node, dict):
                addr = loc_node.get("address") or {}
                if isinstance(addr, dict):
                    parts = [addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")]
                    loc_str = ", ".join(str(p) for p in parts if p) or "Global"
                elif isinstance(addr, str):
                    loc_str = addr
            if str(node.get("jobLocationType", "")).upper() == "TELECOMMUTE":
                loc_str = f"{loc_str} (Remote)" if loc_str != "Remote" else "Remote"

            apply_url = str(node.get("url") or page_url)
            min_y, max_y, tier = parse_job_experience(title, desc)
            emails = extract_emails_from_text(desc, company=company)
            found.append(
                JobListing(
                    id=_job_id("website", company, title),
                    title=title,
                    company=company,
                    location=loc_str,
                    country=infer_country_strict(loc_str),
                    work_mode="remote" if "remote" in loc_str.lower() else ("hybrid" if "hybrid" in desc.lower() else "onsite"),
                    source="company_website",
                    source_attribution=page_url,
                    apply_url=apply_url,
                    contact_email=emails[0] if emails else "",
                    email_source="job_description" if emails else "none",
                    verification_tier="direct_website",
                    verification_label="Direct Company Website",
                    posted_at=str(node.get("datePosted") or ""),
                    description=desc,
                    tags=[company],
                    profession_domain=detect_profession_domain(desc, []),
                    visa_sponsorship="visa" in desc.lower() or "sponsorship" in desc.lower(),
                    min_years_required=min_y,
                    max_years_required=max_y,
                    seniority_tier=tier,
                )
            )
    return found


async def scan_company_careers_url(url: str) -> Tuple[List[JobListing], str]:
    """
    Auto-detect ATS platform (Greenhouse, Lever, Ashby, Workable, Recruitee, SmartRecruiters)
    OR parse Schema.org JobPosting JSON-LD directly from ANY company's own careers website!
    """
    clean_url = (url or "").strip()
    if not clean_url.startswith(("http://", "https://")):
        clean_url = "https://" + clean_url
    if httpx is None:
        return [], "HTTP client unavailable."

    parsed = urlparse(clean_url)
    host = (parsed.netloc or "").lower()
    path_parts = [p for p in parsed.path.split("/") if p]
    fallback_company = host.replace("www.", "").replace("careers.", "").replace("jobs.", "").split(".")[0].title()

    # 1. Auto-detect Greenhouse / Lever / Ashby / Workable / Recruitee / SmartRecruiters URLs
    from ..agents.job_hunter import (
        _fetch_ashby_boards,
        _fetch_greenhouse_boards,
        _fetch_lever_boards,
        _fetch_recruitee_boards,
        _fetch_smartrecruiters_boards,
        _fetch_workable_boards,
    )

    if "greenhouse.io" in host and path_parts:
        slug = path_parts[-1] if path_parts[0] in ("boards", "embed") else path_parts[0]
        jobs = await _fetch_greenhouse_boards([slug], include_defaults=False)
        return jobs, f"Detected Greenhouse ATS board '{slug}' ({len(jobs)} live jobs)."
    if "lever.co" in host and path_parts:
        slug = path_parts[0]
        jobs = await _fetch_lever_boards([slug], include_defaults=False)
        return jobs, f"Detected Lever ATS board '{slug}' ({len(jobs)} live jobs)."
    if "ashbyhq.com" in host and path_parts:
        slug = path_parts[0]
        jobs = await _fetch_ashby_boards([slug], include_defaults=False)
        return jobs, f"Detected Ashby ATS board '{slug}' ({len(jobs)} live jobs)."
    if "workable.com" in host and path_parts:
        slug = path_parts[0]
        jobs = await _fetch_workable_boards([slug], include_defaults=False)
        return jobs, f"Detected Workable ATS board '{slug}' ({len(jobs)} live jobs)."
    if "recruitee.com" in host:
        slug = host.split(".")[0]
        jobs = await _fetch_recruitee_boards([slug], include_defaults=False)
        return jobs, f"Detected Recruitee ATS board '{slug}' ({len(jobs)} live jobs)."
    if "smartrecruiters.com" in host and path_parts:
        slug = path_parts[0]
        jobs = await _fetch_smartrecruiters_boards([slug], include_defaults=False)
        return jobs, f"Detected SmartRecruiters ATS board '{slug}' ({len(jobs)} live jobs)."

    # 2. Fetch the company's own personal careers webpage and inspect for embedded ATS links or JSON-LD JobPostings
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (compatible; CareerPilot/4.0)"}) as client:
            resp = await client.get(clean_url)
            resp.raise_for_status()
            html_body = resp.text[:400000]
    except Exception as exc:
        return [], f"Could not reach {clean_url}: {exc}"

    # Check if the company page embeds a Greenhouse/Lever/Ashby/Workable career board
    gh_m = re.search(r"boards\.greenhouse\.io/([a-zA-Z0-9_-]+)|job-boards\.greenhouse\.io/([a-zA-Z0-9_-]+)", html_body)
    if gh_m:
        slug = gh_m.group(1) or gh_m.group(2)
        jobs = await _fetch_greenhouse_boards([slug], include_defaults=False)
        if jobs:
            return jobs, f"Auto-discovered embedded Greenhouse board '{slug}' on {host} ({len(jobs)} live jobs)."

    lv_m = re.search(r"jobs\.lever\.co/([a-zA-Z0-9_-]+)", html_body)
    if lv_m:
        slug = lv_m.group(1)
        jobs = await _fetch_lever_boards([slug], include_defaults=False)
        if jobs:
            return jobs, f"Auto-discovered embedded Lever board '{slug}' on {host} ({len(jobs)} live jobs)."

    wk_m = re.search(r"apply\.workable\.com/([a-zA-Z0-9_-]+)", html_body)
    if wk_m:
        slug = wk_m.group(1)
        jobs = await _fetch_workable_boards([slug], include_defaults=False)
        if jobs:
            return jobs, f"Auto-discovered embedded Workable board '{slug}' on {host} ({len(jobs)} live jobs)."

    ab_m = re.search(r"jobs\.ashbyhq\.com/([a-zA-Z0-9_-]+)", html_body)
    if ab_m:
        slug = ab_m.group(1)
        jobs = await _fetch_ashby_boards([slug], include_defaults=False)
        if jobs:
            return jobs, f"Auto-discovered embedded Ashby board '{slug}' on {host} ({len(jobs)} live jobs)."

    # Parse Schema.org JobPosting JSON-LD directly from their custom website
    ld_jobs = _extract_json_ld_jobs(html_body, clean_url, fallback_company)
    if ld_jobs:
        return ld_jobs, f"Extracted {len(ld_jobs)} verified JobPosting(s) directly from {host}."

    return [], f"Scanned {host}, but no public ATS feed or Schema.org JobPosting markup was found. Try pasting their direct Greenhouse/Lever/Workable/Ashby careers link."
