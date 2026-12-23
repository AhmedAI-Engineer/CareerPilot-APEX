from __future__ import annotations
import io
import re
from typing import Dict, List
from pypdf import PdfReader
from docx import Document
from ..models import (
    CVStrengthCheck,
    CandidateProfile,
    EducationItem,
    ExperienceItem,
    GuidedProfileRequest,
    utc_now_iso,
)
from ..services.skills import (
    detect_profession_domain,
    extract_canonical_skills,
    extract_dynamic_keywords,
)

SAMPLE_CVS: Dict[str, Dict[str, str]] = {
    "ai_engineer": {
        "label": "Junior AI / ML Engineer (1 yr)",
        "domain": "AI / Software / Data",
        "text": '''Ahmad Awan
AI / Machine Learning Engineer | Computer Vision & Agentic AI
Dubai, UAE | ahmad.ai@example.com | +971-50-5550192 | https://github.com/ahmad-ai

SUMMARY
AI/ML Engineer with 1 year of hands-on experience building Computer Vision, RAG, and multi-agent LLM applications using Python, PyTorch, LangGraph, FastAPI, Docker, and React.

SKILLS
Python, PyTorch, TensorFlow, Scikit-learn, LangChain, LangGraph, LlamaIndex, RAG, LLMs, Generative AI, Agentic AI, Computer Vision, OpenCV, YOLO, MediaPipe, FastAPI, React, PostgreSQL, pgvector, Docker, GitHub Actions, MLflow, ONNX, Azure

EXPERIENCE
Junior AI / ML Engineer — KICS AI Lab (2025 - 2026)
- Built real-time medical imaging and computer vision pipelines using PyTorch, YOLO, OpenCV, and ONNX reducing inference latency by 42%.
- Architected multi-agent RAG workflows with LangGraph, FastAPI, and pgvector with automated evaluation suites.
- Containerized inference services with Docker and CI/CD pipelines via GitHub Actions.

PROJECTS
- NeuroScan AI: Full-stack brain MRI tumor classifier with MobileNetV2, FastAPI, and React deployed on cloud.
- DeafConnect AI: Bidirectional sign-language-to-speech platform achieving 85.25% accuracy.

EDUCATION
B.S. Business & Information Technology (Major in Artificial Intelligence) — UET Lahore (2026)

CERTIFICATIONS
Microsoft Azure AI Certified | Google Data & ML Certificate | IBM AI Engineering
''',
    },
    "registered_nurse": {
        "label": "Registered Nurse (ICU / ER)",
        "domain": "Healthcare & Nursing",
        "text": '''Sara Al-Mansoor, BSN, RN
Registered Nurse — Critical Care & Emergency Medicine
Dubai, UAE | sara.rn@example.com | +971-50-5551234

SUMMARY
Compassionate Registered Nurse with 4 years of acute care, ICU, and emergency triage experience. Skilled in patient assessment, Epic EHR documentation, IV therapy, and multidisciplinary care planning under strict HIPAA and infection control standards.

SKILLS
Patient Care, Clinical Assessment, Triage, ICU, Emergency Care, Medication Administration, Electronic Health Records, Epic, HIPAA, Infection Control, BLS, ACLS, IV Therapy, Wound Care, Vital Signs, Telemetry, Patient Education

EXPERIENCE
Critical Care Registered Nurse — Gulf Medical Center (2023 - Present)
- Managed high-acuity ICU patients (1:2 ratio), performing continuous telemetry monitoring, IV medication titration, and rapid clinical intervention.
- Reduced central-line infection incidents by 28% by championing hospital-wide infection control audits.

Emergency Department Nurse — Crescent City Hospital (2022 - 2023)
- Triaged 45+ daily emergency patients, stabilizing trauma and cardiac cases alongside physicians.

EDUCATION
Bachelor of Science in Nursing (BSN) — University of Sharjah (2021)

CERTIFICATIONS
DHA Registered Nurse License | BLS & ACLS Certified | PALS Certified
''',
    },
    "financial_analyst": {
        "label": "Financial Analyst (FP&A)",
        "domain": "Finance & Accounting",
        "text": '''David Mensah, CFA Level II Candidate
Financial Analyst — Corporate FP&A & Valuation
London, United Kingdom | david.mensah@example.com | +44-7700-900412

SUMMARY
Detail-oriented Financial Analyst with 3 years of experience in financial modeling, budgeting, variance analysis, IFRS reporting, and executive KPI dashboards.

SKILLS
Financial Modeling, Financial Analysis, Budgeting, Forecasting, FP&A, IFRS, GAAP, Excel, VBA, SAP, Power BI, SQL, Valuation, DCF, Risk Management, Variance Analysis, KPI Reporting, Corporate Finance

EXPERIENCE
FP&A Analyst — Meridian Global Logistics (2023 - Present)
- Built 3-statement financial models and rolling 18-month forecasts for a £140M EMEA business unit.
- Automated monthly variance analysis dashboards in Power BI and SQL, cutting close reporting cycle from 7 days to 3 days.

EDUCATION
B.Sc. Accounting & Finance — University of Manchester (2022)

CERTIFICATIONS
ACCA Qualified | Financial Modeling & Valuation Analyst (FMVA)
''',
    },
    "marketing_manager": {
        "label": "Digital Marketing Specialist",
        "domain": "Marketing & Growth",
        "text": '''Elena Rostova
Digital Marketing & Growth Specialist
Berlin, Germany | elena.growth@example.com | +49-151-5550148

SUMMARY
Data-driven Digital Marketing Specialist with 3 years of experience scaling B2B SaaS and e-commerce revenue through SEO, Google Ads, Meta Ads, HubSpot CRM automation, and conversion rate optimization.

SKILLS
Digital Marketing, SEO, SEM, Google Ads, Meta Ads, Performance Marketing, Content Strategy, Copywriting, Email Marketing, CRM, HubSpot, Google Analytics, GA4, Conversion Rate Optimization, A/B Testing, Lead Generation

EXPERIENCE
Growth Marketing Specialist — NordCloud Commerce (2023 - Present)
- Scaled paid acquisition across Google Ads and Meta Ads, improving ROAS from 2.4x to 4.1x.
- Led website A/B testing sprints increasing qualified B2B demo signups by 37%.

EDUCATION
M.A. Marketing & Digital Communication — Humboldt University of Berlin (2022)

CERTIFICATIONS
Google Ads Search & Measurement Certified | HubSpot Inbound Marketing Certified
''',
    },
    "civil_engineer": {
        "label": "Civil / Site Engineer",
        "domain": "Engineering & Construction",
        "text": '''Eng. Omar Al-Qahtani
Civil & Structural Site Engineer — Infrastructure & Commercial Projects
Riyadh, Saudi Arabia | omar.civil@example.com | +966-55-5559810

SUMMARY
Licensed Civil Engineer with 4 years of site supervision, structural QA/QC, BIM/AutoCAD coordination, Primavera P6 scheduling, and NEBOSH HSE compliance on Gulf infrastructure projects.

SKILLS
Civil Engineering, Structural Analysis, AutoCAD, Revit, BIM, Site Supervision, HSE, OSHA, NEBOSH, Quality Control, QA/QC, Project Scheduling, Primavera P6, MS Project, Quantity Surveying, ISO 9001, MEP

EXPERIENCE
Site Civil Engineer — Horizon Infrastructure Contracting (2022 - Present)
- Supervised reinforced concrete and structural steel works for a $95M commercial tower delivered 3 weeks ahead of schedule.
- Managed QA/QC inspections and ISO 9001 compliance with zero lost-time HSE incidents.

EDUCATION
B.Sc. Civil Engineering — King Saud University (2021)

CERTIFICATIONS
Saudi Council of Engineers (SCE) Licensed | NEBOSH IGC
''',
    },
    "supply_chain": {
        "label": "Supply Chain & Logistics",
        "domain": "Operations & Supply Chain",
        "text": '''Tariq Mahmood
Supply Chain & Operations Coordinator — Logistics & Procurement
Dubai, UAE | tariq.ops@example.com | +971-52-5554321

SUMMARY
Results-focused Operations & Supply Chain professional with 3 years of experience optimizing warehouse operations, SAP MM inventory planning, vendor negotiations, and cross-border freight forwarding.

SKILLS
Supply Chain Management, Logistics, Procurement, Inventory Management, Warehouse Operations, ERP, SAP MM, Demand Planning, Vendor Management, Negotiation, Import/Export, Customs Clearance, Freight Forwarding, Six Sigma, Lean, KPI Tracking

EXPERIENCE
Supply Chain Coordinator — Crescent Gulf Distribution (2023 - Present)
- Reduced freight and warehousing costs by 18% through carrier consolidation and Lean workflows.
- Improved on-time order fulfillment from 91% to 98.4% across 4 regional hubs using SAP MM.

EDUCATION
B.B.A. Supply Chain Management — Heriot-Watt University Dubai (2022)

CERTIFICATIONS
CSCP Candidate | Lean Six Sigma Green Belt
''',
    },
    "hr_talent": {
        "label": "HR & Talent Specialist",
        "domain": "Human Resources & Talent",
        "text": '''Nadia Farooq
HR & Talent Acquisition Specialist
Toronto, Canada | nadia.hr@example.com | +1-416-5550175

SUMMARY
People-first HR & Talent Acquisition Specialist with 3 years of full-cycle recruiting, Workday HRIS administration, onboarding program design, and employee relations.

SKILLS
Talent Acquisition, Full-Cycle Recruiting, Employer Branding, Onboarding, Employee Relations, Performance Management, Compensation & Benefits, HRIS, Workday, BambooHR, Labor Law, HR Compliance, Interviewing

EXPERIENCE
Talent Acquisition Specialist — MapleLeaf Digital Group (2023 - Present)
- Hired 45+ professionals across operations, finance, and engineering, reducing time-to-fill from 48 to 27 days.

EDUCATION
B.A. Human Resources Management — York University (2022)

CERTIFICATIONS
SHRM-CP Certified Professional
''',
    },
    "educator": {
        "label": "Teacher / Educator",
        "domain": "Education & Teaching",
        "text": '''Amina Hassan
Mathematics & STEM Educator | Curriculum & E-Learning
Doha, Qatar | amina.teach@example.com | +974-5555-8821

SUMMARY
Dedicated Mathematics & STEM Educator with 4 years of classroom management, differentiated instruction, curriculum design, and LMS digital teaching across international K-12 schools.

SKILLS
Curriculum Design, Lesson Planning, Classroom Management, LMS, Instructional Design, Academic Advising, Assessment Design, E-Learning, Differentiated Instruction, Student Mentoring, Google Classroom, Parent Communication, STEM Teaching

EXPERIENCE
Mathematics Teacher — International Horizon Academy (2022 - Present)
- Designed interactive STEM lesson plans and Google Classroom assessments for 140+ students, raising pass rates by 22%.

EDUCATION
B.Ed. Mathematics & Science Education — Qatar University (2021)

CERTIFICATIONS
PGCE International Teaching Qualification | Google Certified Educator Level 2
''',
    },
}


def compute_cv_strength(profile: CandidateProfile) -> CVStrengthCheck:
    score = 25
    tips: List[str] = []
    if profile.email and profile.phone:
        score += 10
    else:
        tips.append("Add both an email address and phone number so recruiters can reach you fast.")
    if len(profile.skills) >= 8:
        score += 20
    elif len(profile.skills) >= 4:
        score += 12
        tips.append("Add at least 8 core role-specific skills to boost ATS keyword matching.")
    else:
        tips.append("List your key tools, licenses, and core skills so the matcher can rank jobs accurately.")

    if profile.experience:
        score += 18
        all_bullets = " ".join(" ".join(e.highlights) for e in profile.experience)
        if re.search(r"\d+%|[£$€]\d+|\d+\+", all_bullets):
            score += 15
        else:
            tips.append("Add measurable numbers to your work bullets (e.g., 'reduced time by 25%', 'managed 40+ clients').")
    else:
        tips.append("Add at least one work experience or major project entry.")

    if profile.education or profile.certifications:
        score += 12
    else:
        tips.append("Include your education, degree, or industry certifications.")

    score = min(100, score)
    grade = "ATS-Ready Excellent" if score >= 85 else ("Strong Profile" if score >= 70 else "Needs Quick Polish")
    return CVStrengthCheck(score=score, grade=grade, tips=tips[:4])


def build_profile_from_guided_form(req: GuidedProfileRequest, user_id: str = "default") -> CandidateProfile:
    skills = [s.strip() for s in re.split(r"[,;\n]+", req.skills_csv or "") if s.strip()]
    achievements = [line.strip(" -•*") for line in (req.recent_achievements or "").splitlines() if line.strip()]
    if not achievements and req.recent_role:
        achievements = [f"Delivered daily responsibilities as {req.recent_role} with strong reliability and teamwork."]
    exp = [ExperienceItem(role=req.recent_role or req.job_title, company=req.recent_company or "Employer", duration=f"{req.years_experience} yr(s)", highlights=achievements)] if (req.recent_role or req.recent_company) else []
    edu = [EducationItem(degree=req.education.strip(), institution="", year="")] if req.education.strip() else []
    certs = [c.strip() for c in re.split(r"[,;|]+", req.certifications or "") if c.strip()]
    raw_blob = " ".join([req.full_name, req.job_title, req.skills_csv, req.recent_role, req.recent_company, req.recent_achievements, req.education, req.certifications])
    domain = detect_profession_domain(raw_blob, skills)
    summary = f"{req.job_title} with {req.years_experience}+ year(s) of experience in {domain}. Skilled in {', '.join(skills[:8]) if skills else req.job_title}."
    prof = CandidateProfile(
        id=user_id, full_name=req.full_name.strip() or "Candidate", email=req.email.strip(), phone=req.phone.strip(),
        location=req.location.strip() or "Global", headline=req.job_title.strip() or domain,
        profession_domain=domain, years_experience=max(0, req.years_experience), summary=summary,
        skills=skills[:30], experience=exp, education=edu, certifications=certs[:10], raw_text=raw_blob, updated_at=utc_now_iso(),
    )
    prof.cv_strength = compute_cv_strength(prof)
    return prof


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    lower = (filename or "").lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                if row_txt:
                    parts.append(row_txt)
        return "\n".join(parts).strip()
    return content.decode("utf-8", errors="ignore").strip()


def _split_sections(text: str) -> Dict[str, List[str]]:
    headers = {
        "summary": r"^(summary|professional summary|profile|objective|about me)\b",
        "skills": r"^(skills|core competencies|technical skills|key skills|expertise)\b",
        "experience": r"^(experience|work experience|professional experience|employment history)\b",
        "education": r"^(education|academic background|qualifications)\b",
        "projects": r"^(projects|key projects|selected projects|portfolio)\b",
        "certifications": r"^(certifications|licenses|certificates|credentials)\b",
        "languages": r"^(languages)\b",
    }
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched_sec = None
        clean_header = re.sub(r"[:\-—|]+$", "", line).strip()
        if len(clean_header) <= 45:
            for sec, pat in headers.items():
                if re.match(pat, clean_header, flags=re.IGNORECASE):
                    matched_sec = sec
                    break
        if matched_sec:
            current = matched_sec
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _parse_experience(lines: List[str]) -> List[ExperienceItem]:
    items: List[ExperienceItem] = []
    current: ExperienceItem | None = None
    for line in lines:
        is_bullet = bool(re.match(r"^([-*•·]|\d+\.)\s+", line))
        if not is_bullet and ("—" in line or " - " in line or "|" in line or re.search(r"(19|20)\d{2}", line)):
            if current:
                items.append(current)
            dur_match = re.search(
                r"\(?((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*(?:19|20)\d{2}\s*[-–—to]+\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)?\s*(?:19|20)\d{2}))\)?",
                line, flags=re.IGNORECASE,
            )
            duration = dur_match.group(1).strip() if dur_match else ""
            clean_head = re.sub(r"\([^)]*(?:19|20)\d{2}[^)]*\)", "", line).strip()
            parts = re.split(r"\s+[—–|-]\s+|\s*\|\s*", clean_head, maxsplit=1)
            current = ExperienceItem(role=parts[0].strip(" -—|") or "Role", company=parts[1].strip(" -—|") if len(parts) > 1 else "", duration=duration, highlights=[])
        else:
            hl = re.sub(r"^([-*•·]|\d+\.)\s*", "", line).strip()
            if not current:
                current = ExperienceItem(role="Relevant Experience", company="", duration="", highlights=[])
            if hl:
                current.highlights.append(hl)
    if current:
        items.append(current)
    return items[:8]


def _parse_education(lines: List[str]) -> List[EducationItem]:
    out: List[EducationItem] = []
    for line in lines[:5]:
        yr_m = re.search(r"\b((?:19|20)\d{2})\b", line)
        clean = re.sub(r"\(?(?:19|20)\d{2}\)?", "", line).strip(" -—|,")
        parts = re.split(r"\s+[—–|-]\s+|\s*\|\s*", clean, maxsplit=1)
        out.append(EducationItem(degree=parts[0].strip(), institution=parts[1].strip() if len(parts) > 1 else "", year=yr_m.group(1) if yr_m else ""))
    return out


def _estimate_years_experience(text: str, exp_items: List[ExperienceItem]) -> int:
    # 1. Explicit mention like "1 year of experience" or "3+ years experience"
    yrs_m = re.search(r"\b(\d{1,2})\+?\s+years?(?:\s+of)?(?:\s+[a-zA-Z-]+){0,2}\s+experience", text, flags=re.IGNORECASE)
    if yrs_m:
        return min(25, int(yrs_m.group(1)))
    # 2. Compute span from work experience years if present
    years_found: List[int] = []
    for item in exp_items:
        for y in re.findall(r"(20\d{2})", item.duration):
            years_found.append(int(y))
        if re.search(r"present|current", item.duration, flags=re.IGNORECASE):
            years_found.append(2026)
    if len(years_found) >= 2:
        return max(1, min(20, max(years_found) - min(years_found)))
    # 3. Default conservative estimate (1 yr for fresh/early-career)
    return max(1, len(exp_items)) if exp_items else 1


def parse_cv_text(raw_text: str, profile_id: str = "default") -> CandidateProfile:
    text = (raw_text or "").strip()
    sections = _split_sections(text)
    header_lines = sections.get("header", [])

    full_name = re.sub(r"\|.*$", "", header_lines[0][:80]).strip() if header_lines else "Candidate"
    email_m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone_m = re.search(r"(\+?\d[\d\s().-]{7,18}\d)", text)
    links = re.findall(r"https?://[^\s|,;]+", text)
    headline = header_lines[1][:120] if len(header_lines) >= 2 else ""

    location = ""
    for hl in header_lines[1:4]:
        if "@" in hl or "|" in hl:
            for seg in [s.strip() for s in hl.split("|")]:
                if "@" not in seg and "http" not in seg and not re.search(r"\d{5,}", seg):
                    if not location and ("," in seg or len(seg.split()) <= 4):
                        location = seg

    canon_skills = extract_canonical_skills(text)
    explicit_skills: List[str] = []
    for line in sections.get("skills", []):
        for tok in re.split(r"[,•|;/]", line):
            t = tok.strip(" -•*:")
            if 2 <= len(t) <= 38 and len(t.split()) <= 4:
                explicit_skills.append(t)

    merged_skills: List[str] = []
    seen = set()
    for s in canon_skills + explicit_skills:
        if s.lower() not in seen:
            seen.add(s.lower())
            merged_skills.append(s)
    if len(merged_skills) < 6:
        for dyn in extract_dynamic_keywords(text, top_k=12):
            if dyn.lower() not in seen:
                seen.add(dyn.lower())
                merged_skills.append(dyn)

    exp_items = _parse_experience(sections.get("experience", []))
    domain = detect_profession_domain(text, merged_skills)
    years_exp = _estimate_years_experience(text, exp_items)
    summary = " ".join(sections.get("summary", [])).strip() or f"{headline or domain + ' professional'} with experience in {', '.join(merged_skills[:6])}."
    certs = [c.strip(" -*") for line in sections.get("certifications", []) for c in re.split(r"[|•;]", line) if c.strip(" -*")]
    projects = [re.sub(r"^[-*•·]\s*", "", p).strip() for p in sections.get("projects", []) if p.strip()]

    prof = CandidateProfile(
        id=profile_id, full_name=full_name or "Candidate", email=email_m.group(0) if email_m else "",
        phone=phone_m.group(1).strip() if phone_m else "", location=location or "Global",
        headline=headline or f"{domain} Specialist", profession_domain=domain, years_experience=years_exp,
        summary=summary, skills=merged_skills[:30], experience=exp_items,
        education=_parse_education(sections.get("education", [])), certifications=certs[:10],
        projects=projects[:6], links=links[:5], raw_text=text, updated_at=utc_now_iso(),
    )
    prof.cv_strength = compute_cv_strength(prof)
    return prof
