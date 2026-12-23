from __future__ import annotations
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


PlanTier = Literal["free", "pro", "enterprise"]
PDFTemplateStyle = Literal["modern", "tech", "harvard"]


class UserPublic(BaseModel):
    id: str
    email: str = ""
    full_name: str = "Guest Workspace"
    is_guest: bool = True
    plan: PlanTier = "free"
    created_at: str = Field(default_factory=utc_now_iso)


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    token: str
    user: UserPublic


class PlanUpgradeRequest(BaseModel):
    plan: PlanTier


class UsageStatus(BaseModel):
    plan: PlanTier
    plan_label: str
    price_monthly: str
    hunts_used: int
    hunts_limit: int
    tailors_used: int
    tailors_limit: int
    outreach_used: int
    outreach_limit: int
    features: List[str]


class IntegrationKeysInput(BaseModel):
    jsearch_rapidapi_key: Optional[str] = None
    serpapi_key: Optional[str] = None
    jooble_api_key: Optional[str] = None
    adzuna_app_id: Optional[str] = None
    adzuna_app_key: Optional[str] = None
    himalayas_api_key: Optional[str] = None
    findwork_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    xai_grok_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    huggingface_api_key: Optional[str] = None
    cerebras_api_key: Optional[str] = None
    preferred_llm: Optional[str] = None
    ollama_model: Optional[str] = None


class IntegrationKeysStatus(BaseModel):
    jsearch_connected: bool = False
    serpapi_connected: bool = False
    jooble_connected: bool = False
    adzuna_connected: bool = False
    himalayas_connected: bool = False
    findwork_connected: bool = False
    gemini_connected: bool = False
    groq_connected: bool = False
    deepseek_connected: bool = False
    xai_grok_connected: bool = False
    openrouter_connected: bool = False
    huggingface_connected: bool = False
    cerebras_connected: bool = False
    preferred_llm: str = "auto"
    active_llm_Count: int = 0


class ExperienceItem(BaseModel):
    role: str = ""
    company: str = ""
    duration: str = ""
    highlights: List[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str = ""
    institution: str = ""
    year: str = ""


class CVStrengthCheck(BaseModel):
    score: int = 70
    grade: str = "Good"
    tips: List[str] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    id: str = "default"
    full_name: str = "Candidate"
    email: str = ""
    phone: str = ""
    location: str = ""
    headline: str = ""
    profession_domain: str = "General"
    years_experience: int = 1
    summary: str = ""
    skills: List[str] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    education: List[EducationItem] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=lambda: ["English"])
    links: List[str] = Field(default_factory=list)
    raw_text: str = ""
    cv_strength: Optional[CVStrengthCheck] = None
    updated_at: str = Field(default_factory=utc_now_iso)


class GuidedProfileRequest(BaseModel):
    full_name: str
    email: str = ""
    phone: str = ""
    location: str = ""
    job_title: str
    years_experience: int = 1
    skills_csv: str = ""
    recent_role: str = ""
    recent_company: str = ""
    recent_achievements: str = ""
    education: str = ""
    certifications: str = ""


ExperienceLevelFilter = Literal["auto", "intern", "entry", "mid", "senior", "lead", "any"]


class SearchPreferences(BaseModel):
    target_titles: List[str] = Field(default_factory=list)
    countries: List[str] = Field(default_factory=lambda: ["Remote / Global"])
    cities: List[str] = Field(default_factory=list)
    work_modes: List[Literal["remote", "hybrid", "onsite"]] = Field(
        default_factory=lambda: ["remote", "hybrid", "onsite"]
    )
    # STRICT LINKEDIN-STYLE FILTERS (ON BY DEFAULT!)
    strict_country_filter: bool = True
    include_worldwide_remote: bool = False
    strict_experience_filter: bool = True
    experience_level: ExperienceLevelFilter = "auto"
    max_years_above_cv: int = Field(default=2, ge=0, le=10)
    visa_sponsorship: bool = False
    min_match_score: int = Field(default=0, ge=0, le=90)
    max_jobs: int = Field(default=50, ge=5, le=150)
    sources: List[str] = Field(
        default_factory=lambda: [
            "jsearch",
            "serpapi",
            "jooble",
            "adzuna",
            "findwork",
            "greenhouse",
            "lever",
            "ashby",
            "workable",
            "recruitee",
            "smartrecruiters",
            "remotive",
            "jobicy",
            "himalayas",
            "arbeitnow",
            "remoteok",
            "themuse",
            "weworkremotely",
            "workingnomads",
            "hackernews",
        ]
    )
    custom_company_urls: List[str] = Field(default_factory=list)
    include_regional_verified_portals: bool = True


VerificationTier = Literal["verified_ats", "verified_aggregator", "verified_board", "direct_website"]
EmailSourceType = Literal["job_description", "job_page_scan", "manual", "none"]
JobSeniorityTier = Literal["intern", "entry", "mid", "senior", "lead", "unspecified"]


class JobListing(BaseModel):
    id: str
    title: str
    company: str
    location: str = "Remote"
    country: str = "Remote / Global"
    work_mode: Literal["remote", "hybrid", "onsite"] = "remote"
    salary_text: str = ""
    source: str = "remotive"
    source_attribution: str = ""
    apply_url: str = ""
    contact_email: str = ""
    email_source: EmailSourceType = "none"
    verification_tier: VerificationTier = "verified_board"
    verification_label: str = "Verified Public Board"
    ats_platform: str = "Company Career Portal"
    ats_tip: str = ""
    posted_at: str = ""
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    profession_domain: str = "General"
    visa_sponsorship: bool = False
    min_years_required: Optional[int] = None
    max_years_required: Optional[int] = None
    seniority_tier: JobSeniorityTier = "unspecified"
    scam_risk_score: float = 0.0
    scam_flags: List[str] = Field(default_factory=list)


class SkillGapStep(BaseModel):
    skill: str
    priority: Literal["high", "medium", "low"] = "high"
    estimated_boost: int = 5
    suggestion: str = ""


# --- Exact ATS Simulation & Diagnostics Models (Jobscan + Rezi + Resume Worded Parity) ---
class KeywordFrequencyRow(BaseModel):
    keyword: str
    category: Literal["Hard Skill", "Soft Skill", "Tool / Platform", "Domain Keyword"] = "Hard Skill"
    jd_mentions: int = 1
    cv_mentions: int = 0
    status: Literal["exact", "synonym", "missing"] = "missing"
    matched_via: str = ""
    importance: Literal["Critical", "High", "Recommended"] = "High"


class ATSPlatformSimResult(BaseModel):
    platform: str
    vendor_share: str = ""
    compatibility_score: float = 90.0
    status: Literal["Pass", "Warning", "Optimize"] = "Pass"
    note: str = ""


class FormattingCheckItem(BaseModel):
    check_name: str
    passed: bool = True
    detail: str = ""


class PowerBulletSuggestion(BaseModel):
    original: str
    upgraded: str
    reason: str


class ATSScanRequest(BaseModel):
    profile: CandidateProfile
    job_title: str = "Target Role"
    company: str = "Target Company"
    job_description: str
    job_url: str = ""


class ATSScanReport(BaseModel):
    overall_match_score: float
    projected_tailored_score: float
    match_grade: str = "A • Strong Fit"
    hard_skills_score: float
    soft_skills_score: float
    experience_alignment_score: float
    title_alignment_score: float
    parseability_score: float
    impact_metrics_score: float
    recruiter_readability_score: float
    exact_matched_count: int = 0
    synonym_matched_count: int = 0
    missing_count: int = 0
    keyword_matrix: List[KeywordFrequencyRow] = Field(default_factory=list)
    ats_simulations: List[ATSPlatformSimResult] = Field(default_factory=list)
    formatting_checks: List[FormattingCheckItem] = Field(default_factory=list)
    power_rewrites: List[PowerBulletSuggestion] = Field(default_factory=list)
    executive_verdict: str = ""
    top_fixes: List[str] = Field(default_factory=list)


class BulletRewriteRequest(BaseModel):
    profile: CandidateProfile
    bullet: str
    target_role: str = ""
    target_keywords: List[str] = Field(default_factory=list)


class BulletRewriteResponse(BaseModel):
    original: str
    rewritten: str
    action_verb_strong: bool = True
    quantified: bool = True
    keywords_woven: List[str] = Field(default_factory=list)
    llm_mode: str = "heuristic"


class MatchResult(BaseModel):
    job: JobListing
    total_score: float
    skill_score: float
    experience_score: float
    title_score: float
    semantic_score: float
    hard_skills_score: float = 80.0
    soft_skills_score: float = 82.0
    ats_parseability_score: float = 92.0
    impact_metrics_score: float = 84.0
    match_grade: str = "A • Strong Fit"
    salary_benchmark: str = ""
    experience_fit_label: str = "Good Experience Fit"
    matched_skills: List[str] = Field(default_factory=list)
    synonym_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    reasons: List[str] = Field(default_factory=list)
    skill_gap_roadmap: List[SkillGapStep] = Field(default_factory=list)


class VerificationReport(BaseModel):
    passed: bool = True
    faithfulness_score: float = 100.0
    verified_claims: List[str] = Field(default_factory=list)
    flagged_claims: List[str] = Field(default_factory=list)
    prompt_injection_detected: bool = False
    injection_patterns: List[str] = Field(default_factory=list)
    notes: str = ""


class TailoredCV(BaseModel):
    id: str
    job_id: str
    job_title: str
    company: str
    summary: str
    highlighted_skills: List[str] = Field(default_factory=list)
    tailored_experience: List[ExperienceItem] = Field(default_factory=list)
    base_ats_score: float = 72.0
    ats_score: float = 0.0
    ats_boost_delta: float = 0.0
    ats_keywords_matched: List[str] = Field(default_factory=list)
    ats_keywords_missing: List[str] = Field(default_factory=list)
    cover_letter: str = ""
    recruiter_dm: str = ""
    outreach_email_subject: str = ""
    outreach_email_body: str = ""
    verification_report: VerificationReport = Field(default_factory=VerificationReport)
    ats_report: Optional[ATSScanReport] = None
    llm_mode: str = "heuristic"
    created_at: str = Field(default_factory=utc_now_iso)


ApplicationStatus = Literal["Saved", "Ready", "Applied", "Interview", "Offer", "Rejected"]


class ApplicationRecord(BaseModel):
    id: str
    job_id: str
    job_title: str
    company: str
    location: str = ""
    source: str = ""
    apply_url: str = ""
    contact_email: str = ""
    status: ApplicationStatus = "Saved"
    match_score: float = 0.0
    tailored_cv_id: Optional[str] = None
    notes: str = ""
    follow_up_date: Optional[str] = None
    updated_at: str = Field(default_factory=utc_now_iso)


OutreachStatus = Literal["Draft", "Approved", "Sent", "Simulated", "Replied", "Skipped"]


class OutreachItem(BaseModel):
    id: str
    job_id: str
    job_title: str
    company: str
    apply_url: str = ""
    recipient_email: str = ""
    email_source: EmailSourceType = "none"
    subject: str
    body: str
    tailored_cv_id: Optional[str] = None
    status: OutreachStatus = "Draft"
    scheduled_follow_up: Optional[str] = None
    sent_at: Optional[str] = None
    delivery_note: str = ""
    created_at: str = Field(default_factory=utc_now_iso)


class EmailAccountConfig(BaseModel):
    provider: Literal["gmail", "outlook", "yahoo", "custom"] = "gmail"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    email_address: str = ""
    app_password: str = ""
    from_name: str = ""
    daily_limit: int = Field(default=25, ge=1, le=50)
    delay_seconds: float = Field(default=4.0, ge=1.0, le=30.0)
    verified: bool = False
    updated_at: str = Field(default_factory=utc_now_iso)


class EmailAccountPublicStatus(BaseModel):
    connected: bool = False
    provider: str = "gmail"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    email_address: str = ""
    from_name: str = ""
    daily_limit: int = 25
    delay_seconds: float = 4.0
    verified: bool = False
    has_password: bool = False


class InterviewQuestion(BaseModel):
    category: Literal["Technical / Role", "Behavioral", "Skill Gap", "Company / Strategy"]
    question: str
    why_asked: str
    coaching_tip: str


class InterviewPrepPack(BaseModel):
    job_id: str
    job_title: str
    company: str
    company_brief: str
    questions: List[InterviewQuestion] = Field(default_factory=list)
    negotiation_tips: List[str] = Field(default_factory=list)
    checklist: List[str] = Field(default_factory=list)


class MockAnswerEvalRequest(BaseModel):
    question: str
    answer: str
    job_title: str = ""
    skills: List[str] = Field(default_factory=list)


class MockAnswerEvalResponse(BaseModel):
    score: int
    verdict: str
    strengths: List[str]
    improvements: List[str]
    star_checklist: Dict[str, bool]


class AgentStepTrace(BaseModel):
    agent_name: str
    status: Literal["ok", "warning", "error"] = "ok"
    latency_ms: float = 0.0
    summary: str = ""


class AgentTrace(BaseModel):
    trace_id: str
    pipeline: str
    total_latency_ms: float = 0.0
    steps: List[AgentStepTrace] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)


class HuntRequest(BaseModel):
    profile: CandidateProfile
    preferences: SearchPreferences


class HuntResponse(BaseModel):
    matches: List[MatchResult]
    sources_queried: List[str]
    source_counts: Dict[str, int]
    total_raw_fetched: int = 0
    filtered_out_country: int = 0
    filtered_out_experience: int = 0
    deduplicated_count: int = 0
    live_jobs_count: int = 0
    verified_ats_count: int = 0
    cache_hits: int = 0
    missing_premium_aggregators: bool = False
    trace: AgentTrace


class ScanCompanyUrlRequest(BaseModel):
    url: str
    profile: Optional[CandidateProfile] = None


class TailorRequest(BaseModel):
    profile: CandidateProfile
    job: JobListing
    tone: Literal["professional", "confident", "warm"] = "professional"


class BulkPrepareRequest(BaseModel):
    profile: CandidateProfile
    jobs: List[JobListing]
    match_scores: Dict[str, float] = Field(default_factory=dict)
    tone: Literal["professional", "confident", "warm"] = "professional"
    scan_pages_for_email: bool = True


class ExtractEmailRequest(BaseModel):
    apply_url: str
    company: str = ""
    description: str = ""


class ExtractEmailResponse(BaseModel):
    best_email: str = ""
    all_emails: List[str] = Field(default_factory=list)
    email_source: EmailSourceType = "none"
    note: str = ""


class InterviewPrepRequest(BaseModel):
    profile: CandidateProfile
    job: JobListing
    missing_skills: List[str] = Field(default_factory=list)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class SavedAnswer(BaseModel):
    id: str
    category: Literal["Motivation", "Work Authorization", "Salary & Notice", "Experience", "Custom"] = "Custom"
    question: str
    answer: str
    updated_at: str = Field(default_factory=utc_now_iso)


class SavedAnswerInput(BaseModel):
    category: Literal["Motivation", "Work Authorization", "Salary & Notice", "Experience", "Custom"] = "Custom"
    question: str = Field(min_length=3, max_length=250)
    answer: str = Field(min_length=1, max_length=2500)


class NetworkContact(BaseModel):
    id: str
    name: str
    role: str = "Recruiter / Hiring Manager"
    company: str
    email: str = ""
    linkedin_url: str = ""
    status: Literal["To Reach Out", "Contacted", "Replied", "Referred"] = "To Reach Out"
    notes: str = ""
    updated_at: str = Field(default_factory=utc_now_iso)


class NetworkContactInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    role: str = "Recruiter / Hiring Manager"
    company: str = Field(min_length=1, max_length=100)
    email: str = ""
    linkedin_url: str = ""
    status: Literal["To Reach Out", "Contacted", "Replied", "Referred"] = "To Reach Out"
    notes: str = ""


class LinkedInOptimizeRequest(BaseModel):
    profile: CandidateProfile
    target_role: str = ""


class LinkedInOptimizationResult(BaseModel):
    seo_score: int = 85
    headline: str
    about_section: str
    featured_skills: List[str] = Field(default_factory=list)
    referral_template: str = ""
    checklist: List[str] = Field(default_factory=list)


class ExtensionTrackAppliedRequest(BaseModel):
    company: str
    job_title: str = "External Application"
    apply_url: str = ""
    source: str = "chrome_extension"
    notes: str = "Auto-tracked by CareerPilot Chrome Extension on confirmation page"
