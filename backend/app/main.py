from __future__ import annotations
import csv
import io
import uuid
from typing import Dict, List, Optional
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from .agents.cv_parser import (
    SAMPLE_CVS,
    build_profile_from_guided_form,
    compute_cv_strength,
    extract_text_from_bytes,
    parse_cv_text,
)
from .agents.interview_prep import build_interview_prep, evaluate_mock_answer
from .agents.linkedin_optimizer import optimize_linkedin_profile
from .agents.matcher import rank_jobs
from .agents.orchestrator import run_job_hunt_pipeline, run_tailor_and_verify_pipeline
from .auth import create_access_token, decode_access_token
from .config import settings
from .db import PLAN_SPECS, db
from .models import (
    ATSScanReport,
    ATSScanRequest,
    ApplicationRecord,
    ApplicationStatus,
    AuthResponse,
    BulkPrepareRequest,
    BulletRewriteRequest,
    BulletRewriteResponse,
    CandidateProfile,
    ChangePasswordRequest,
    ExtensionTrackAppliedRequest,
    EmailAccountConfig,
    EmailAccountPublicStatus,
    EmailSourceType,
    ExtractEmailRequest,
    ExtractEmailResponse,
    GuidedProfileRequest,
    HuntRequest,
    HuntResponse,
    IntegrationKeysInput,
    IntegrationKeysStatus,
    InterviewPrepPack,
    InterviewPrepRequest,
    LinkedInOptimizationResult,
    LinkedInOptimizeRequest,
    LoginRequest,
    NetworkContact,
    NetworkContactInput,
    MockAnswerEvalRequest,
    MockAnswerEvalResponse,
    OutreachItem,
    PDFTemplateStyle,
    PlanUpgradeRequest,
    RegisterRequest,
    SavedAnswer,
    SavedAnswerInput,
    ScanCompanyUrlRequest,
    SearchPreferences,
    TailorRequest,
    TailoredCV,
    UsageStatus,
    UserPublic,
    utc_now_iso,
)
from .services.ats_simulator import rewrite_bullet_ethically, run_exact_ats_scan
from .services.cache import job_cache
from .services.company_scanner import scan_company_careers_url
from .services.email_extractor import scan_job_page_for_emails
from .services.inbox_sync import sync_inbox_confirmations
from .services.outreach import PROVIDER_SMTP_PRESETS, send_approved_batch, test_smtp_connection
from .services.pdf_export import render_tailored_cv_pdf
from .services.rate_limit import SlidingWindowLimiter

app = FastAPI(
    title="CareerPilot Apex v6.0 — AI Career Copilot & Exact ATS OS",
    description="Commercial Multi-Tenant AI Career Copilot — 20+ Live Job Channels, 8 AI/LLM Routers (Gemini, Groq, DeepSeek, Grok, OpenRouter, Cerebras, HuggingFace, Ollama), Exact 6-Vendor ATS Simulator, Zero-Fabrication CV Tailor & Throttled Outreach.",
    version="6.0.0",
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

limiter = SlidingWindowLimiter(limit_per_minute=settings.rate_limit_per_minute)


@app.middleware("http")
async def production_guard_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.url.path != "/api/health":
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = limiter.allow(client_ip)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": f"Rate limit reached. Please pause {retry_after}s and retry."},
                headers={"Retry-After": str(retry_after)},
            )
    try:
        response = await call_next(request)
    except Exception:
        return JSONResponse(status_code=500, content={"detail": "Unexpected server error. Please try again."})
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def _resolve_user_id(authorization: Optional[str], token_query: Optional[str] = None) -> str:
    raw = ""
    if authorization and authorization.lower().startswith("bearer "):
        raw = authorization.split(" ", 1)[1].strip()
    elif token_query:
        raw = token_query.strip()
    if raw:
        payload = decode_access_token(raw)
        if payload and payload.get("sub"):
            user = db.get_user(str(payload["sub"]))
            if user:
                return user.id
    return "default"


def get_current_user_id(
    authorization: Optional[str] = Header(default=None),
    token: Optional[str] = Query(default=None),
) -> str:
    return _resolve_user_id(authorization, token)


class ParseTextRequest(BaseModel):
    text: str


class CreateApplicationRequest(BaseModel):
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


class UpdateApplicationRequest(BaseModel):
    status: Optional[ApplicationStatus] = None
    notes: Optional[str] = None
    follow_up_date: Optional[str] = None
    tailored_cv_id: Optional[str] = None


class CreateOutreachRequest(BaseModel):
    job_id: str
    job_title: str
    company: str
    apply_url: str = ""
    recipient_email: str = ""
    email_source: EmailSourceType = "none"
    subject: str
    body: str
    tailored_cv_id: Optional[str] = None


class UpdateOutreachRequest(BaseModel):
    recipient_email: Optional[str] = None
    email_source: Optional[EmailSourceType] = None
    subject: Optional[str] = None
    body: Optional[str] = None


class BulkOutreachAction(BaseModel):
    item_ids: List[str]
    dry_run: bool = True


# --- Auth ---
@app.post("/api/auth/guest", response_model=AuthResponse)
def start_guest_session() -> AuthResponse:
    user = db.create_guest_user()
    return AuthResponse(token=create_access_token(user.id, is_guest=True), user=user)


@app.post("/api/auth/register", response_model=AuthResponse)
def register_account(req: RegisterRequest, authorization: Optional[str] = Header(default=None)) -> AuthResponse:
    cid = _resolve_user_id(authorization)
    try:
        user = db.register_user(req.full_name, req.email, req.password, upgrade_guest_id=cid if cid != "default" else None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return AuthResponse(token=create_access_token(user.id, is_guest=False), user=user)


@app.post("/api/auth/login", response_model=AuthResponse)
def login_account(req: LoginRequest) -> AuthResponse:
    user = db.authenticate_user(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return AuthResponse(token=create_access_token(user.id, is_guest=False), user=user)


@app.get("/api/auth/me", response_model=UserPublic)
def get_me(user_id: str = Depends(get_current_user_id)) -> UserPublic:
    return db.get_user(user_id) or UserPublic(id=user_id, full_name="Workspace User", is_guest=True)


# --- SaaS Plans & Billing ---
@app.get("/api/billing/plans")
def list_plans() -> dict:
    return {"plans": PLAN_SPECS}


@app.get("/api/billing/usage", response_model=UsageStatus)
def get_usage(user_id: str = Depends(get_current_user_id)) -> UsageStatus:
    return db.get_usage_status(user_id)


@app.post("/api/billing/upgrade", response_model=UsageStatus)
def upgrade_plan(req: PlanUpgradeRequest, user_id: str = Depends(get_current_user_id)) -> UsageStatus:
    db.set_user_plan(user_id, req.plan)
    return db.get_usage_status(user_id)


# --- In-App Integrations & API Keys Vault ---
@app.get("/api/integrations", response_model=IntegrationKeysStatus)
def get_integrations(user_id: str = Depends(get_current_user_id)) -> IntegrationKeysStatus:
    return db.get_integration_status(user_id)


@app.put("/api/integrations", response_model=IntegrationKeysStatus)
def save_integrations(req: IntegrationKeysInput, user_id: str = Depends(get_current_user_id)) -> IntegrationKeysStatus:
    status = db.save_integration_keys(user_id, req)
    job_cache.clear()
    return status


# --- Health ---
@app.get("/api/health")
def health(user_id: str = Depends(get_current_user_id)) -> dict:
    email_status = db.get_email_public_status(user_id)
    integ = db.get_integration_status(user_id)
    llm_mode = settings.active_llm_mode
    pref = integ.preferred_llm
    provider_labels = [
        ("gemini", integ.gemini_connected, f"gemini ({settings.gemini_model})"),
        ("groq", integ.groq_connected, f"groq ({settings.groq_model})"),
        ("deepseek", integ.deepseek_connected, f"deepseek ({settings.deepseek_model})"),
        ("grok", integ.xai_grok_connected, f"xai-grok ({settings.xai_grok_model})"),
        ("openrouter", integ.openrouter_connected, f"openrouter ({settings.openrouter_model})"),
        ("cerebras", integ.cerebras_connected, f"cerebras ({settings.cerebras_model})"),
        ("huggingface", integ.huggingface_connected, f"huggingface ({settings.huggingface_model})"),
    ]
    matched_pref = next((lbl for key, ok, lbl in provider_labels if pref == key and ok), None)
    if matched_pref:
        llm_mode = matched_pref
    elif pref == "ollama":
        llm_mode = f"ollama ({settings.ollama_model})"
    else:
        first_active = next((lbl for _, ok, lbl in provider_labels if ok), None)
        if first_active:
            llm_mode = first_active
    return {
        "status": "ok",
        "version": "6.0.0",
        "multi_tenant": True,
        "db_mode": "SQLite WAL (Production Concurrent)",
        "total_workspaces": db.count_users(),
        "cache": job_cache.stats(),
        "llm_mode": llm_mode,
        "active_llm_count": integ.active_llm_Count,
        "smtp_enabled": email_status.connected,
        "connected_email": email_status.email_address,
        "outreach_daily_limit": email_status.daily_limit,
    }


# --- Profile & CV Parser ---
@app.get("/api/samples")
def list_samples() -> List[Dict[str, str]]:
    return [{"key": k, "label": v["label"], "domain": v["domain"]} for k, v in SAMPLE_CVS.items()]


@app.post("/api/profile/sample/{sample_key}", response_model=CandidateProfile)
def load_sample_profile(sample_key: str, user_id: str = Depends(get_current_user_id)) -> CandidateProfile:
    if sample_key not in SAMPLE_CVS:
        raise HTTPException(status_code=404, detail="Sample CV not found")
    return db.save_profile(user_id, parse_cv_text(SAMPLE_CVS[sample_key]["text"], profile_id=user_id))


@app.post("/api/profile/guided", response_model=CandidateProfile)
def create_guided_profile(req: GuidedProfileRequest, user_id: str = Depends(get_current_user_id)) -> CandidateProfile:
    return db.save_profile(user_id, build_profile_from_guided_form(req, user_id=user_id))


@app.post("/api/profile/upload", response_model=CandidateProfile)
async def upload_cv(file: UploadFile = File(...), user_id: str = Depends(get_current_user_id)) -> CandidateProfile:
    raw_bytes = await file.read()
    if len(raw_bytes) > 6 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 6 MB limit.")
    text = extract_text_from_bytes(file.filename or "resume.txt", raw_bytes)
    if len(text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Could not read text from this file (may be a scanned image). Try Paste Text or the Guided Builder.")
    return db.save_profile(user_id, parse_cv_text(text, profile_id=user_id))


@app.post("/api/profile/parse-text", response_model=CandidateProfile)
def parse_pasted_cv(req: ParseTextRequest, user_id: str = Depends(get_current_user_id)) -> CandidateProfile:
    if len(req.text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Please enter at least a few lines describing your experience.")
    return db.save_profile(user_id, parse_cv_text(req.text, profile_id=user_id))


@app.get("/api/profile", response_model=Optional[CandidateProfile])
def get_profile(user_id: str = Depends(get_current_user_id)) -> Optional[CandidateProfile]:
    return db.get_profile(user_id)


@app.put("/api/profile", response_model=CandidateProfile)
def update_profile(profile: CandidateProfile, user_id: str = Depends(get_current_user_id)) -> CandidateProfile:
    profile.cv_strength = compute_cv_strength(profile)
    profile.updated_at = utc_now_iso()
    return db.save_profile(user_id, profile)


# --- Strict Job Hunt, Personal Company Website Scanner & Email Extractor ---
@app.post("/api/jobs/hunt", response_model=HuntResponse)
async def api_hunt_jobs(req: HuntRequest, user_id: str = Depends(get_current_user_id)) -> HuntResponse:
    db.save_profile(user_id, req.profile)
    return await run_job_hunt_pipeline(user_id, req.profile, req.preferences)


@app.post("/api/jobs/scan-company-url")
async def api_scan_company_url(req: ScanCompanyUrlRequest, user_id: str = Depends(get_current_user_id)) -> dict:
    jobs, message = await scan_company_careers_url(req.url)
    profile = req.profile or db.get_profile(user_id)
    if profile and jobs:
        loose_prefs = SearchPreferences(strict_country_filter=False, strict_experience_filter=False, max_jobs=40)
        matches, _, _ = rank_jobs(profile, jobs, loose_prefs)
        return {"message": message, "count": len(matches), "matches": [m.model_dump() for m in matches]}
    return {"message": message, "count": len(jobs), "matches": []}


@app.post("/api/jobs/extract-email", response_model=ExtractEmailResponse)
async def api_extract_email(req: ExtractEmailRequest) -> ExtractEmailResponse:
    best, all_emails, src, note = await scan_job_page_for_emails(req.apply_url, req.company, req.description)
    return ExtractEmailResponse(best_email=best, all_emails=all_emails, email_source=src, note=note)


@app.post("/api/bulk/prepare")
async def api_bulk_prepare(req: BulkPrepareRequest, user_id: str = Depends(get_current_user_id)) -> dict:
    db.save_profile(user_id, req.profile)
    prepared_items: List[dict] = []
    emails_found = 0
    for job in req.jobs[:15]:
        tailored, _ = await run_tailor_and_verify_pipeline(user_id, req.profile, job, tone=req.tone)
        email = job.contact_email
        email_src: EmailSourceType = job.email_source
        if not email and req.scan_pages_for_email:
            found_email, _, found_src, _ = await scan_job_page_for_emails(job.apply_url, job.company, job.description)
            if found_email:
                email, email_src = found_email, found_src
        if email:
            emails_found += 1

        existing_app = next((a for a in db.list_applications(user_id) if a.job_id == job.id), None)
        if existing_app:
            existing_app.tailored_cv_id = tailored.id
            existing_app.contact_email = email or existing_app.contact_email
            if existing_app.status == "Saved":
                existing_app.status = "Ready"
            existing_app.updated_at = utc_now_iso()
            db.save_application(user_id, existing_app)
        else:
            db.save_application(
                user_id,
                ApplicationRecord(
                    id=f"app_{uuid.uuid4().hex[:10]}", job_id=job.id, job_title=job.title, company=job.company,
                    location=job.location, source=job.source, apply_url=job.apply_url, contact_email=email,
                    status="Ready", match_score=req.match_scores.get(job.id, 0.0), tailored_cv_id=tailored.id,
                ),
            )

        existing_out = next((o for o in db.list_outreach(user_id) if o.job_id == job.id and o.status in ("Draft", "Approved")), None)
        if existing_out:
            existing_out.tailored_cv_id = tailored.id
            if email:
                existing_out.recipient_email = email
                existing_out.email_source = email_src
            existing_out.subject = tailored.outreach_email_subject
            existing_out.body = tailored.outreach_email_body
            out_item = db.save_outreach(user_id, existing_out)
        else:
            out_item = db.save_outreach(
                user_id,
                OutreachItem(
                    id=f"out_{uuid.uuid4().hex[:10]}", job_id=job.id, job_title=job.title, company=job.company,
                    apply_url=job.apply_url, recipient_email=email, email_source=email_src,
                    subject=tailored.outreach_email_subject, body=tailored.outreach_email_body,
                    tailored_cv_id=tailored.id, status="Draft",
                ),
            )
        prepared_items.append({"job_id": job.id, "company": job.company, "outreach_id": out_item.id, "recipient_email": email})
    return {"prepared_count": len(prepared_items), "emails_found_count": emails_found, "items": prepared_items}


# --- Exact ATS Scanner & Ethical Bullet Enhancer (Jobscan + Rezi + Resume Worded Parity) ---
@app.post("/api/ats/scan", response_model=ATSScanReport)
def api_exact_ats_scan(req: ATSScanRequest, user_id: str = Depends(get_current_user_id)) -> ATSScanReport:
    if len(req.job_description.strip()) < 20:
        raise HTTPException(status_code=400, detail="Paste at least 20 characters of the target job description to run an exact ATS scan.")
    db.save_profile(user_id, req.profile)
    return run_exact_ats_scan(
        profile=req.profile,
        job_title=req.job_title,
        company=req.company,
        job_description=req.job_description,
        job_url=req.job_url,
    )


@app.post("/api/ats/rewrite-bullet", response_model=BulletRewriteResponse)
async def api_rewrite_bullet(req: BulletRewriteRequest, user_id: str = Depends(get_current_user_id)) -> BulletRewriteResponse:
    if len(req.bullet.strip()) < 5:
        raise HTTPException(status_code=400, detail="Enter a work bullet point to enhance.")
    return await rewrite_bullet_ethically(
        profile=req.profile,
        bullet=req.bullet,
        target_role=req.target_role,
        target_keywords=req.target_keywords,
        user_keys=db.get_integration_keys_raw(user_id),
    )


# --- Tailor & PDF ---
@app.post("/api/tailor", response_model=TailoredCV)
async def api_tailor_cv(req: TailorRequest, user_id: str = Depends(get_current_user_id)) -> TailoredCV:
    tailored, _ = await run_tailor_and_verify_pipeline(user_id, req.profile, req.job, tone=req.tone)
    return tailored


@app.get("/api/tailor", response_model=List[TailoredCV])
def list_tailored_cvs(user_id: str = Depends(get_current_user_id)) -> List[TailoredCV]:
    return db.list_tailored_cvs(user_id)


@app.get("/api/tailor/{cv_id}/pdf")
def download_tailored_pdf(
    cv_id: str,
    template: PDFTemplateStyle = Query(default="modern"),
    user_id: str = Depends(get_current_user_id),
) -> Response:
    tailored = db.get_tailored_cv(user_id, cv_id)
    if not tailored:
        raise HTTPException(status_code=404, detail="Tailored CV not found")
    profile = db.get_profile(user_id) or CandidateProfile()
    pdf_bytes = render_tailored_cv_pdf(profile, tailored, template=template)
    safe_name = (profile.full_name or "Candidate").replace(" ", "_")
    safe_co = "".join(c for c in (tailored.company or "Company") if c.isalnum() or c in ("-", "_"))[:28]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_{safe_co}_{template.upper()}_CV.pdf"'},
    )


# --- Personal Email Config ---
@app.get("/api/email-config", response_model=EmailAccountPublicStatus)
def get_email_config_status(user_id: str = Depends(get_current_user_id)) -> EmailAccountPublicStatus:
    return db.get_email_public_status(user_id)


@app.post("/api/email-config/test")
def api_test_and_save_email(cfg: EmailAccountConfig, user_id: str = Depends(get_current_user_id)) -> dict:
    if cfg.provider in PROVIDER_SMTP_PRESETS:
        cfg.smtp_host, cfg.smtp_port = PROVIDER_SMTP_PRESETS[cfg.provider]
    existing = db.get_email_config(user_id)
    if not cfg.app_password and existing and existing.email_address == cfg.email_address:
        cfg.app_password = existing.app_password
    ok, msg = test_smtp_connection(cfg)
    cfg.verified = ok
    cfg.updated_at = utc_now_iso()
    if ok:
        db.save_email_config(user_id, cfg)
    return {"verified": ok, "message": msg, "status": db.get_email_public_status(user_id).model_dump()}


@app.delete("/api/email-config")
def disconnect_email_account(user_id: str = Depends(get_current_user_id)) -> dict:
    db.clear_email_config(user_id)
    return {"disconnected": True}


# --- Kanban Applications & CSV ---
@app.get("/api/applications", response_model=List[ApplicationRecord])
def get_applications(user_id: str = Depends(get_current_user_id)) -> List[ApplicationRecord]:
    return db.list_applications(user_id)


@app.get("/api/applications/export.csv")
def export_applications_csv(user_id: str = Depends(get_current_user_id)) -> Response:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Company", "Job Title", "Status", "Match %", "Location", "Source", "Email", "Follow-Up", "Apply URL", "Notes"])
    for a in db.list_applications(user_id):
        w.writerow([a.company, a.job_title, a.status, a.match_score, a.location, a.source, a.contact_email, a.follow_up_date or "", a.apply_url, a.notes])
    return Response(content=buf.getvalue().encode("utf-8"), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="careerpilot_applications.csv"'})


@app.post("/api/applications", response_model=ApplicationRecord)
def create_application(req: CreateApplicationRequest, user_id: str = Depends(get_current_user_id)) -> ApplicationRecord:
    for existing in db.list_applications(user_id):
        if existing.job_id == req.job_id:
            if req.tailored_cv_id:
                existing.tailored_cv_id = req.tailored_cv_id
                existing.status = "Ready" if existing.status == "Saved" else existing.status
                existing.updated_at = utc_now_iso()
                return db.save_application(user_id, existing)
            return existing
    return db.save_application(user_id, ApplicationRecord(id=f"app_{uuid.uuid4().hex[:10]}", **req.model_dump()))


@app.patch("/api/applications/{app_id}", response_model=ApplicationRecord)
def patch_application(app_id: str, req: UpdateApplicationRequest, user_id: str = Depends(get_current_user_id)) -> ApplicationRecord:
    rec = db.get_application(user_id, app_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Application not found")
    for fld in ("status", "notes", "follow_up_date", "tailored_cv_id"):
        val = getattr(req, fld)
        if val is not None:
            setattr(rec, fld, val)
    rec.updated_at = utc_now_iso()
    return db.save_application(user_id, rec)


@app.delete("/api/applications/{app_id}")
def remove_application(app_id: str, user_id: str = Depends(get_current_user_id)) -> dict:
    if not db.delete_application(user_id, app_id):
        raise HTTPException(status_code=404, detail="Application not found")
    return {"deleted": True}


# --- Outreach Queue ---
@app.get("/api/outreach", response_model=List[OutreachItem])
def get_outreach_queue(user_id: str = Depends(get_current_user_id)) -> List[OutreachItem]:
    return db.list_outreach(user_id)


@app.post("/api/outreach", response_model=OutreachItem)
def enqueue_outreach(req: CreateOutreachRequest, user_id: str = Depends(get_current_user_id)) -> OutreachItem:
    return db.save_outreach(
        user_id,
        OutreachItem(
            id=f"out_{uuid.uuid4().hex[:10]}", job_id=req.job_id, job_title=req.job_title, company=req.company,
            apply_url=req.apply_url, recipient_email=req.recipient_email.strip(), email_source=req.email_source,
            subject=req.subject, body=req.body, tailored_cv_id=req.tailored_cv_id, status="Draft",
        ),
    )


@app.patch("/api/outreach/{item_id}", response_model=OutreachItem)
def patch_outreach_item(item_id: str, req: UpdateOutreachRequest, user_id: str = Depends(get_current_user_id)) -> OutreachItem:
    item = db.get_outreach(user_id, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Outreach item not found")
    if req.recipient_email is not None:
        item.recipient_email = req.recipient_email.strip()
        item.email_source = req.email_source or ("manual" if item.recipient_email else "none")
    if req.subject is not None:
        item.subject = req.subject
    if req.body is not None:
        item.body = req.body
    return db.save_outreach(user_id, item)


@app.post("/api/outreach/approve")
def approve_outreach_batch(req: BulkOutreachAction, user_id: str = Depends(get_current_user_id)) -> dict:
    updated = []
    for oid in req.item_ids:
        item = db.get_outreach(user_id, oid)
        if item and item.status == "Draft":
            item.status = "Approved"
            db.save_outreach(user_id, item)
            updated.append(item)
    return {"approved_count": len(updated), "items": [i.model_dump() for i in updated]}


@app.post("/api/outreach/send")
async def send_outreach_batch(req: BulkOutreachAction, user_id: str = Depends(get_current_user_id)) -> dict:
    profile = db.get_profile(user_id)
    processed, warnings = await send_approved_batch(user_id, req.item_ids, profile=profile, dry_run=req.dry_run)
    for item in processed:
        if item.status in ("Sent", "Simulated"):
            for rec in db.list_applications(user_id):
                if rec.job_id == item.job_id and rec.status in ("Saved", "Ready"):
                    rec.status = "Applied"
                    rec.follow_up_date = item.scheduled_follow_up
                    rec.updated_at = utc_now_iso()
                    db.save_application(user_id, rec)
    return {"processed_count": len(processed), "items": [i.model_dump() for i in processed], "warnings": warnings}


@app.delete("/api/outreach/{item_id}")
def delete_outreach_item(item_id: str, user_id: str = Depends(get_current_user_id)) -> dict:
    if not db.delete_outreach(user_id, item_id):
        raise HTTPException(status_code=404, detail="Outreach item not found")
    return {"deleted": True}


# --- Interview Prep & STAR Coach ---
@app.post("/api/interview-prep", response_model=InterviewPrepPack)
async def api_interview_prep(req: InterviewPrepRequest, user_id: str = Depends(get_current_user_id)) -> InterviewPrepPack:
    return await build_interview_prep(req.profile, req.job, missing_skills=req.missing_skills, user_keys=db.get_integration_keys_raw(user_id))


@app.post("/api/interview-prep/evaluate", response_model=MockAnswerEvalResponse)
def api_eval_mock_answer(req: MockAnswerEvalRequest) -> MockAnswerEvalResponse:
    return evaluate_mock_answer(req.question, req.answer, req.skills)


# --- Analytics & Privacy ---
@app.get("/api/analytics")
def get_analytics(user_id: str = Depends(get_current_user_id)) -> dict:
    apps = db.list_applications(user_id)
    cvs = db.list_tailored_cvs(user_id)
    outreach = db.list_outreach(user_id)
    traces = db.list_traces(user_id, 25)
    status_counts = {s: 0 for s in ["Saved", "Ready", "Applied", "Interview", "Offer", "Rejected"]}
    for a in apps:
        status_counts[a.status] = status_counts.get(a.status, 0) + 1
    avg_ats = round(sum(c.ats_score for c in cvs) / len(cvs), 1) if cvs else 0.0
    avg_faith = round(sum(c.verification_report.faithfulness_score for c in cvs) / len(cvs), 1) if cvs else 100.0
    return {
        "status_counts": status_counts,
        "total_applications": len(apps),
        "total_tailored_cvs": len(cvs),
        "outreach_sent_or_simulated": sum(1 for o in outreach if o.status in ("Sent", "Simulated")),
        "avg_ats_score": avg_ats,
        "avg_faithfulness_score": avg_faith,
        "prompt_injections_blocked": sum(1 for c in cvs if c.verification_report.prompt_injection_detected),
        "llm_mode": settings.active_llm_mode,
        "cache": job_cache.stats(),
        "total_workspaces": db.count_users(),
        "traces": [t.model_dump() for t in traces],
    }


@app.get("/api/privacy/export")
def export_my_data(user_id: str = Depends(get_current_user_id)) -> dict:
    return db.export_user_data(user_id)


@app.delete("/api/privacy/delete-all")
def delete_my_data(user_id: str = Depends(get_current_user_id)) -> dict:
    db.wipe_user_data(user_id)
    return {"deleted": True, "message": "All data in your private workspace has been permanently deleted."}


# --- v5: Change Password ---
@app.post("/api/auth/change-password")
def api_change_password(req: ChangePasswordRequest, user_id: str = Depends(get_current_user_id)) -> dict:
    ok = db.change_password(user_id, req.current_password, req.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail="Current password is incorrect (or you are in a Guest account).")
    return {"updated": True, "message": "Password updated successfully."}


# --- v5: Saved Application Q&A Bank (Simplify / Glever style) ---
@app.get("/api/qa-bank", response_model=List[SavedAnswer])
def list_qa_bank(user_id: str = Depends(get_current_user_id)) -> List[SavedAnswer]:
    items = db.list_qa(user_id)
    if not items:
        # Provide helpful starter templates so users see how it works immediately
        prof = db.get_profile(user_id)
        name = prof.full_name if prof else "Candidate"
        role = prof.headline if prof else "my target role"
        starters = [
            SavedAnswer(
                id="qa_default_1",
                category="Work Authorization",
                question="Will you now or in the future require sponsorship for employment visa status?",
                answer="Please update this with your exact work authorization or visa sponsorship status for your target country.",
            ),
            SavedAnswer(
                id="qa_default_2",
                category="Salary & Notice",
                question="What is your notice period and expected compensation?",
                answer="Available to start within 2–4 weeks. Compensation is flexible and aligned with market rates for the role and responsibilities.",
            ),
            SavedAnswer(
                id="qa_default_3",
                category="Motivation",
                question="Briefly tell us about yourself and why you are applying.",
                answer=f"I am {name}, specializing in {role}. I enjoy solving real problems with measurable impact and would love to contribute to your team.",
            ),
        ]
        for s in starters:
            db.save_qa(user_id, s)
        return starters
    return items


@app.post("/api/qa-bank", response_model=SavedAnswer)
def create_qa_answer(req: SavedAnswerInput, user_id: str = Depends(get_current_user_id)) -> SavedAnswer:
    qa = SavedAnswer(id=f"qa_{uuid.uuid4().hex[:10]}", **req.model_dump())
    return db.save_qa(user_id, qa)


@app.delete("/api/qa-bank/{qa_id}")
def delete_qa_answer(qa_id: str, user_id: str = Depends(get_current_user_id)) -> dict:
    if not db.delete_qa(user_id, qa_id):
        raise HTTPException(status_code=404, detail="Saved answer not found")
    return {"deleted": True}


# --- v5: Networking & Recruiter Contacts CRM (Teal / Huntr style) ---
@app.get("/api/contacts", response_model=List[NetworkContact])
def list_contacts(user_id: str = Depends(get_current_user_id)) -> List[NetworkContact]:
    return db.list_contacts(user_id)


@app.post("/api/contacts", response_model=NetworkContact)
def create_contact(req: NetworkContactInput, user_id: str = Depends(get_current_user_id)) -> NetworkContact:
    c = NetworkContact(id=f"cnt_{uuid.uuid4().hex[:10]}", **req.model_dump())
    return db.save_contact(user_id, c)


@app.patch("/api/contacts/{contact_id}", response_model=NetworkContact)
def update_contact(contact_id: str, req: NetworkContactInput, user_id: str = Depends(get_current_user_id)) -> NetworkContact:
    existing = db.get_contact(user_id, contact_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Contact not found")
    updated = NetworkContact(id=contact_id, **req.model_dump())
    return db.save_contact(user_id, updated)


@app.delete("/api/contacts/{contact_id}")
def delete_contact(contact_id: str, user_id: str = Depends(get_current_user_id)) -> dict:
    if not db.delete_contact(user_id, contact_id):
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"deleted": True}


# --- v5: LinkedIn Profile Optimizer & Insider Referral Writer (Careerflow + Jobright) ---
@app.post("/api/linkedin/optimize", response_model=LinkedInOptimizationResult)
async def api_optimize_linkedin(req: LinkedInOptimizeRequest, user_id: str = Depends(get_current_user_id)) -> LinkedInOptimizationResult:
    return await optimize_linkedin_profile(req.profile, target_role=req.target_role, user_keys=db.get_integration_keys_raw(user_id))


# --- v5: 1-Click Gmail / Outlook IMAP Inbox Confirmation Auto-Sync ---
@app.post("/api/tracker/sync-inbox")
def api_sync_inbox(user_id: str = Depends(get_current_user_id)) -> dict:
    return sync_inbox_confirmations(user_id, max_emails=40)


# --- v5: Chrome Autofill & Auto-Track Extension Endpoints ---
@app.get("/api/extension/profile")
def extension_get_autofill_bundle(user_id: str = Depends(get_current_user_id)) -> dict:
    prof = db.get_profile(user_id)
    qa = db.list_qa(user_id)
    return {
        "profile": prof.model_dump() if prof else None,
        "qa_bank": [q.model_dump() for q in qa],
    }


@app.post("/api/extension/track-applied", response_model=ApplicationRecord)
def extension_track_applied(req: ExtensionTrackAppliedRequest, user_id: str = Depends(get_current_user_id)) -> ApplicationRecord:
    from datetime import datetime, timedelta, timezone
    follow_up = (datetime.now(timezone.utc) + timedelta(days=6)).date().isoformat()

    # Update existing tracker card if company matches, otherwise create a brand-new 'Applied' card!
    co_low = req.company.strip().lower()
    for existing in db.list_applications(user_id):
        if co_low and (co_low in existing.company.lower() or existing.company.lower() in co_low):
            existing.status = "Applied"
            existing.follow_up_date = existing.follow_up_date or follow_up
            existing.notes = (existing.notes + f" | {req.notes}").strip(" |")
            existing.updated_at = utc_now_iso()
            return db.save_application(user_id, existing)

    rec = ApplicationRecord(
        id=f"app_{uuid.uuid4().hex[:10]}",
        job_id=f"ext_{uuid.uuid4().hex[:8]}",
        job_title=req.job_title or "External Portal Role",
        company=req.company or "Company",
        location="External Career Site",
        source=req.source,
        apply_url=req.apply_url,
        status="Applied",
        match_score=0.0,
        follow_up_date=follow_up,
        notes=req.notes,
    )
    return db.save_application(user_id, rec)
