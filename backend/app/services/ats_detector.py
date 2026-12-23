from __future__ import annotations
from typing import Tuple


def detect_ats_platform(apply_url: str, source: str = "") -> Tuple[str, str]:
    """Detect the Applicant Tracking System behind a job URL and return (ats_name, ats_tip)."""
    hay = f"{apply_url or ''} {source or ''}".lower()
    if "greenhouse" in hay:
        return "Greenhouse ATS", "Greenhouse parses exact skill keywords & clean single-column PDFs; Chrome Extension autofill fully supported."
    if "lever.co" in hay or "lever:" in hay:
        return "Lever ATS", "Lever highlights concise bullet metrics & GitHub/LinkedIn links; Chrome Extension autofill fully supported."
    if "workday" in hay or "myworkdayjobs" in hay:
        return "Workday ATS", "Workday splits work history by date — use standard Month Year formats and single-column PDF."
    if "ashbyhq" in hay or "ashby:" in hay:
        return "Ashby ATS", "Ashby scores role-specific competencies & custom screener answers; use your Saved Q&A Bank."
    if "workable" in hay or "workable:" in hay:
        return "Workable ATS", "Workable screens top skills & location match first; Chrome Extension autofill fully supported."
    if "smartrecruiters" in hay:
        return "SmartRecruiters ATS", "SmartRecruiters ranks candidates by keyword overlap & experience years; keep titles clear."
    if "recruitee" in hay:
        return "Recruitee ATS", "Recruitee favors concise summaries and direct portfolio links."
    if "icims" in hay:
        return "iCIMS ATS", "iCIMS prefers standard section headers (Experience, Skills, Education) without tables."
    if "taleo" in hay:
        return "Oracle Taleo ATS", "Taleo requires exact keyword matches from the job description in your Skills section."
    if "linkedin" in hay:
        return "LinkedIn Apply", "Optimize your LinkedIn Headline & About section first — recruiters view your profile alongside your CV."
    if "indeed" in hay:
        return "Indeed Apply", "Keep your PDF under 2 pages with exact job-title alignment in the top summary."
    return "Company Career Portal", "Use the Chrome Extension or Return Tracker to auto-log your submission once completed."
