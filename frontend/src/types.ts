export type PlanTier = 'free' | 'pro' | 'enterprise';
export type PDFTemplateStyle = 'modern' | 'tech' | 'harvard';

export interface UserPublic {
  id: string;
  email: string;
  full_name: string;
  is_guest: boolean;
  plan: PlanTier;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserPublic;
}

export interface UsageStatus {
  plan: PlanTier;
  plan_label: string;
  price_monthly: string;
  hunts_used: number;
  hunts_limit: number;
  tailors_used: number;
  tailors_limit: number;
  outreach_used: number;
  outreach_limit: number;
  features: string[];
}

export interface IntegrationKeysStatus {
  jsearch_connected: boolean;
  serpapi_connected: boolean;
  jooble_connected: boolean;
  adzuna_connected: boolean;
  himalayas_connected: boolean;
  findwork_connected?: boolean;
  gemini_connected: boolean;
  groq_connected: boolean;
  deepseek_connected?: boolean;
  xai_grok_connected?: boolean;
  openrouter_connected?: boolean;
  huggingface_connected?: boolean;
  cerebras_connected?: boolean;
  preferred_llm?: string;
  active_llm_Count?: number;
}

export interface ExperienceItem {
  role: string;
  company: string;
  duration: string;
  highlights: string[];
}

export interface EducationItem {
  degree: string;
  institution: string;
  year: string;
}

export interface CVStrengthCheck {
  score: number;
  grade: string;
  tips: string[];
}

export interface CandidateProfile {
  id: string;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  headline: string;
  profession_domain: string;
  years_experience: number;
  summary: string;
  skills: string[];
  experience: ExperienceItem[];
  education: EducationItem[];
  certifications: string[];
  projects: string[];
  languages: string[];
  links: string[];
  raw_text: string;
  cv_strength?: CVStrengthCheck | null;
  updated_at?: string;
}

export type WorkMode = 'remote' | 'hybrid' | 'onsite';
export type ExperienceLevelFilter = 'auto' | 'intern' | 'entry' | 'mid' | 'senior' | 'lead' | 'any';
export type VerificationTier = 'verified_ats' | 'verified_aggregator' | 'verified_board' | 'direct_website';
export type EmailSourceType = 'job_description' | 'job_page_scan' | 'manual' | 'none';
export type JobSeniorityTier = 'intern' | 'entry' | 'mid' | 'senior' | 'lead' | 'unspecified';

export interface SearchPreferences {
  target_titles: string[];
  countries: string[];
  cities: string[];
  work_modes: WorkMode[];
  strict_country_filter: boolean;
  include_worldwide_remote: boolean;
  strict_experience_filter: boolean;
  experience_level: ExperienceLevelFilter;
  max_years_above_cv: number;
  visa_sponsorship: boolean;
  min_match_score: number;
  max_jobs: number;
  sources: string[];
  custom_company_urls: string[];
  include_regional_verified_portals: boolean;
}

export interface JobListing {
  id: string;
  title: string;
  company: string;
  location: string;
  country: string;
  work_mode: WorkMode;
  salary_text: string;
  source: string;
  source_attribution: string;
  apply_url: string;
  contact_email: string;
  email_source: EmailSourceType;
  verification_tier: VerificationTier;
  verification_label: string;
  ats_platform?: string;
  ats_tip?: string;
  posted_at: string;
  description: string;
  tags: string[];
  profession_domain: string;
  visa_sponsorship: boolean;
  min_years_required?: number | null;
  max_years_required?: number | null;
  seniority_tier: JobSeniorityTier;
  scam_risk_score: number;
  scam_flags: string[];
}

export interface SkillGapStep {
  skill: string;
  priority: 'high' | 'medium' | 'low';
  estimated_boost: number;
  suggestion: string;
}

export interface KeywordFrequencyRow {
  keyword: string;
  category: 'Hard Skill' | 'Soft Skill' | 'Tool / Platform' | 'Domain Keyword';
  jd_mentions: number;
  cv_mentions: number;
  status: 'exact' | 'synonym' | 'missing';
  matched_via: string;
  importance: 'Critical' | 'High' | 'Recommended';
}

export interface ATSPlatformSimResult {
  platform: string;
  vendor_share: string;
  compatibility_score: number;
  status: 'Pass' | 'Warning' | 'Optimize';
  note: string;
}

export interface FormattingCheckItem {
  check_name: string;
  passed: boolean;
  detail: string;
}

export interface PowerBulletSuggestion {
  original: string;
  upgraded: string;
  reason: string;
}

export interface ATSScanReport {
  overall_match_score: number;
  projected_tailored_score: number;
  match_grade: string;
  hard_skills_score: number;
  soft_skills_score: number;
  experience_alignment_score: number;
  title_alignment_score: number;
  parseability_score: number;
  impact_metrics_score: number;
  recruiter_readability_score: number;
  exact_matched_count: number;
  synonym_matched_count: number;
  missing_count: number;
  keyword_matrix: KeywordFrequencyRow[];
  ats_simulations: ATSPlatformSimResult[];
  formatting_checks: FormattingCheckItem[];
  power_rewrites: PowerBulletSuggestion[];
  executive_verdict: string;
  top_fixes: string[];
}

export interface BulletRewriteResponse {
  original: string;
  rewritten: string;
  action_verb_strong: boolean;
  quantified: boolean;
  keywords_woven: string[];
  llm_mode: string;
}

export interface MatchResult {
  job: JobListing;
  total_score: number;
  skill_score: number;
  experience_score: number;
  title_score: number;
  semantic_score: number;
  hard_skills_score?: number;
  soft_skills_score?: number;
  ats_parseability_score?: number;
  impact_metrics_score?: number;
  match_grade?: string;
  salary_benchmark?: string;
  experience_fit_label: string;
  matched_skills: string[];
  synonym_skills?: string[];
  missing_skills: string[];
  reasons: string[];
  skill_gap_roadmap: SkillGapStep[];
}

export interface VerificationReport {
  passed: boolean;
  faithfulness_score: number;
  verified_claims: string[];
  flagged_claims: string[];
  prompt_injection_detected: boolean;
  injection_patterns: string[];
  notes: string;
}

export interface TailoredCV {
  id: string;
  job_id: string;
  job_title: string;
  company: string;
  summary: string;
  highlighted_skills: string[];
  tailored_experience: ExperienceItem[];
  base_ats_score?: number;
  ats_score: number;
  ats_boost_delta?: number;
  ats_keywords_matched: string[];
  ats_keywords_missing: string[];
  cover_letter: string;
  recruiter_dm: string;
  outreach_email_subject: string;
  outreach_email_body: string;
  verification_report: VerificationReport;
  ats_report?: ATSScanReport | null;
  llm_mode: string;
  created_at: string;
}

export type ApplicationStatus = 'Saved' | 'Ready' | 'Applied' | 'Interview' | 'Offer' | 'Rejected';

export interface ApplicationRecord {
  id: string;
  job_id: string;
  job_title: string;
  company: string;
  location: string;
  source: string;
  apply_url: string;
  contact_email: string;
  status: ApplicationStatus;
  match_score: number;
  tailored_cv_id?: string | null;
  notes: string;
  follow_up_date?: string | null;
  updated_at: string;
}

export type OutreachStatus = 'Draft' | 'Approved' | 'Sent' | 'Simulated' | 'Replied' | 'Skipped';

export interface OutreachItem {
  id: string;
  job_id: string;
  job_title: string;
  company: string;
  apply_url: string;
  recipient_email: string;
  email_source: EmailSourceType;
  subject: string;
  body: string;
  tailored_cv_id?: string | null;
  status: OutreachStatus;
  scheduled_follow_up?: string | null;
  sent_at?: string | null;
  delivery_note: string;
  created_at: string;
}

export interface EmailAccountPublicStatus {
  connected: boolean;
  provider: 'gmail' | 'outlook' | 'yahoo' | 'custom';
  smtp_host: string;
  smtp_port: number;
  email_address: string;
  from_name: string;
  daily_limit: number;
  delay_seconds: number;
  verified: boolean;
  has_password: boolean;
}

export interface InterviewQuestion {
  category: 'Technical / Role' | 'Behavioral' | 'Skill Gap' | 'Company / Strategy';
  question: string;
  why_asked: string;
  coaching_tip: string;
}

export interface InterviewPrepPack {
  job_id: string;
  job_title: string;
  company: string;
  company_brief: string;
  questions: InterviewQuestion[];
  negotiation_tips: string[];
  checklist: string[];
}

export interface MockAnswerEvalResponse {
  score: number;
  verdict: string;
  strengths: string[];
  improvements: string[];
  star_checklist: Record<string, boolean>;
}

export interface AgentStepTrace {
  agent_name: string;
  status: 'ok' | 'warning' | 'error';
  latency_ms: number;
  summary: string;
}

export interface AgentTrace {
  trace_id: string;
  pipeline: string;
  total_latency_ms: number;
  steps: AgentStepTrace[];
  created_at: string;
}

export interface HuntResponse {
  matches: MatchResult[];
  sources_queried: string[];
  source_counts: Record<string, number>;
  total_raw_fetched: number;
  filtered_out_country: number;
  filtered_out_experience: number;
  deduplicated_count: number;
  live_jobs_count: number;
  verified_ats_count: number;
  cache_hits: number;
  missing_premium_aggregators: boolean;
  trace: AgentTrace;
}

export interface AnalyticsSummary {
  status_counts: Record<string, number>;
  total_applications: number;
  total_tailored_cvs: number;
  outreach_sent_or_simulated: number;
  avg_ats_score: number;
  avg_faithfulness_score: number;
  prompt_injections_blocked: number;
  llm_mode: string;
  cache?: { active_cached_feeds: number; capacity: number };
  total_workspaces?: number;
  traces: AgentTrace[];
}

export interface SavedAnswer {
  id: string;
  category: 'Motivation' | 'Work Authorization' | 'Salary & Notice' | 'Experience' | 'Custom';
  question: string;
  answer: string;
  updated_at: string;
}

export interface NetworkContact {
  id: string;
  name: string;
  role: string;
  company: string;
  email: string;
  linkedin_url: string;
  status: 'To Reach Out' | 'Contacted' | 'Replied' | 'Referred';
  notes: string;
  updated_at: string;
}

export interface LinkedInOptimizationResult {
  seo_score: number;
  headline: string;
  about_section: string;
  featured_skills: string[];
  referral_template: string;
  checklist: string[];
}

export interface PendingExternalApply {
  job_id: string;
  job_title: string;
  company: string;
  location: string;
  source: string;
  apply_url: string;
  contact_email: string;
  match_score: number;
}

export type NavTab =
  | 'onboarding'
  | 'matches'
  | 'ats_scanner'
  | 'tailor'
  | 'outreach'
  | 'tracker'
  | 'toolkit'
  | 'analytics';
