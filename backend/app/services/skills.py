from __future__ import annotations
import re
from collections import Counter
from typing import Dict, List, Set, Tuple

DOMAIN_SKILLS: Dict[str, List[str]] = {
    "AI / Software / Data": [
        "Python", "TypeScript", "JavaScript", "Java", "C++", "Go", "Rust", "SQL", "NoSQL",
        "PyTorch", "TensorFlow", "Scikit-learn", "LangChain", "LangGraph", "LlamaIndex",
        "RAG", "LLMs", "Generative AI", "Agentic AI", "AI Agents", "Prompt Engineering",
        "Computer Vision", "OpenCV", "YOLO", "MediaPipe", "NLP", "Deep Learning",
        "Machine Learning", "MLOps", "MLflow", "ONNX", "FastAPI", "Django", "Flask", "Node.js",
        "React", "Next.js", "Tailwind CSS", "PostgreSQL", "pgvector", "Qdrant", "Redis",
        "Docker", "Kubernetes", "AWS", "Azure", "GCP", "CI/CD", "GitHub Actions", "Git",
        "REST API", "GraphQL", "Data Science", "Pandas", "Spark", "Airflow", "Power BI", "Tableau",
    ],
    "Healthcare & Nursing": [
        "Patient Care", "Clinical Assessment", "Triage", "ICU", "Emergency Care", "Medication Administration",
        "Electronic Health Records", "EHR", "Epic", "Cerner", "HIPAA", "Infection Control",
        "BLS", "ACLS", "PALS", "IV Therapy", "Wound Care", "Vital Signs", "Care Planning",
        "Phlebotomy", "Telemetry", "Clinical Documentation", "Nursing License", "Registered Nurse",
        "Multidisciplinary Team", "Patient Education", "Quality Assurance", "Clinical Trials", "Pharmacy",
    ],
    "Finance & Accounting": [
        "Financial Modeling", "Financial Analysis", "Budgeting", "Forecasting", "FP&A", "IFRS", "GAAP",
        "Excel", "VBA", "SAP", "Oracle NetSuite", "QuickBooks", "Xero", "Bloomberg", "SQL", "Power BI",
        "Valuation", "DCF", "Risk Management", "Audit", "Internal Controls", "Tax Compliance",
        "Accounts Payable", "Accounts Receivable", "General Ledger", "Variance Analysis", "CFA", "CPA", "ACCA",
        "Portfolio Management", "Corporate Finance", "Treasury", "KPI Reporting", "M&A",
    ],
    "Marketing & Growth": [
        "Digital Marketing", "SEO", "SEM", "Google Ads", "Meta Ads", "Performance Marketing",
        "Content Strategy", "Copywriting", "Social Media Marketing", "Email Marketing", "CRM",
        "HubSpot", "Salesforce", "Google Analytics", "GA4", "Conversion Rate Optimization", "CRO",
        "A/B Testing", "Brand Management", "Market Research", "Go-To-Market", "Lead Generation",
        "Product Marketing", "Influencer Marketing", "Public Relations", "Canva", "Figma", "Copy Editing",
    ],
    "Engineering & Construction": [
        "AutoCAD", "Revit", "BIM", "SolidWorks", "ANSYS", "MATLAB", "PLC", "SCADA",
        "Structural Analysis", "Civil Engineering", "Mechanical Engineering", "Electrical Engineering",
        "Site Supervision", "HSE", "OSHA", "NEBOSH", "Quality Control", "QA/QC", "Project Scheduling",
        "Primavera P6", "MS Project", "Quantity Surveying", "MEP", "HVAC", "Lean Manufacturing",
        "Six Sigma", "ISO 9001", "CAD", "Root Cause Analysis", "Commissioning",
    ],
    "Operations & Supply Chain": [
        "Supply Chain Management", "Logistics", "Procurement", "Inventory Management", "Warehouse Operations",
        "ERP", "SAP MM", "Demand Planning", "Vendor Management", "Negotiation", "Import/Export",
        "Customs Clearance", "Freight Forwarding", "Six Sigma", "Lean", "Process Improvement",
        "SOP Development", "Operations Management", "Fleet Management", "Cost Reduction", "KPI Tracking",
    ],
    "Sales & Business Development": [
        "B2B Sales", "Enterprise Sales", "Account Management", "Pipeline Management", "CRM", "Salesforce",
        "HubSpot", "Cold Outreach", "Negotiation", "Contract Closing", "Client Relations",
        "Key Account Management", "Lead Qualification", "Revenue Growth", "Territory Planning",
        "Proposal Writing", "Consultative Selling", "SaaS Sales", "Customer Success",
    ],
    "Human Resources & Talent": [
        "Talent Acquisition", "Full-Cycle Recruiting", "Employer Branding", "Onboarding",
        "Employee Relations", "Performance Management", "Compensation & Benefits", "Payroll",
        "HRIS", "Workday", "BambooHR", "Labor Law", "HR Compliance", "Training & Development",
        "Succession Planning", "Diversity & Inclusion", "Workforce Planning", "Interviewing",
    ],
    "Legal & Compliance": [
        "Contract Drafting", "Contract Review", "Corporate Law", "Regulatory Compliance", "GDPR",
        "AML", "KYC", "Due Diligence", "Legal Research", "Litigation Support", "Intellectual Property",
        "Risk Assessment", "Policy Drafting", "Commercial Law", "Governance", "Arbitration",
    ],
    "Education & Teaching": [
        "Curriculum Design", "Lesson Planning", "Classroom Management", "LMS", "Instructional Design",
        "Academic Advising", "Assessment Design", "E-Learning", "Differentiated Instruction",
        "Student Mentoring", "Special Education", "Google Classroom", "Parent Communication", "STEM Teaching",
    ],
    "Design & Creative": [
        "UX Design", "UI Design", "Figma", "Adobe Creative Suite", "Photoshop", "Illustrator",
        "Prototyping", "User Research", "Wireframing", "Design Systems", "Video Editing", "Motion Graphics",
    ],
    "Hospitality & Customer Support": [
        "Customer Service", "Guest Relations", "Zendesk", "Intercom", "Conflict Resolution",
        "Event Planning", "Front Desk Operations", "Food Safety", "HACCP", "Team Supervision",
        "Multilingual Support", "SLA Management", "Client Onboarding", "Escalation Management",
    ],
}

# Multi-Profession Skill Equivalence & Synonym Graph
# If candidate has ANY skill on the right, they satisfy the concept on the left!
SKILL_EQUIVALENTS: Dict[str, Set[str]] = {
    "generative ai": {"llms", "rag", "langchain", "langgraph", "llamaindex", "prompt engineering", "openai", "gemini"},
    "agentic ai": {"langgraph", "langchain", "ai agents", "llamaindex", "rag", "llms"},
    "ai agents": {"langgraph", "langchain", "agentic ai", "llamaindex", "rag"},
    "llms": {"langchain", "langgraph", "llamaindex", "rag", "generative ai", "nlp"},
    "deep learning": {"pytorch", "tensorflow", "computer vision", "yolo", "nlp"},
    "machine learning": {"scikit-learn", "pytorch", "tensorflow", "deep learning", "data science", "yolo"},
    "mlops": {"docker", "mlflow", "ci/cd", "github actions", "kubernetes", "onnx", "fastapi"},
    "rest api": {"fastapi", "django", "flask", "node.js"},
    "ci/cd": {"github actions", "docker", "kubernetes"},
    "cloud": {"aws", "azure", "gcp"},
    "ehr": {"electronic health records", "epic", "cerner"},
    "electronic health records": {"ehr", "epic", "cerner"},
    "critical care": {"icu", "emergency care", "telemetry", "acls"},
    "financial reporting": {"ifrs", "gaap", "fp&a", "variance analysis"},
    "paid media": {"google ads", "meta ads", "sem", "performance marketing"},
    "cad": {"autocad", "revit", "solidworks", "bim"},
    "hse": {"osha", "nebosh", "iso 9001"},
    "erp": {"sap", "sap mm", "oracle netsuite"},
    "hris": {"workday", "bamboohr"},
}

ALL_CANONICAL_SKILLS: List[str] = []
_SKILL_LOWER_TO_CANONICAL: Dict[str, str] = {}
for _dom, _items in DOMAIN_SKILLS.items():
    for _sk in _items:
        _low = _sk.lower()
        if _low not in _SKILL_LOWER_TO_CANONICAL:
            _SKILL_LOWER_TO_CANONICAL[_low] = _sk
            ALL_CANONICAL_SKILLS.append(_sk)

STOPWORDS: Set[str] = {
    "the", "and", "for", "with", "that", "this", "from", "have", "will", "your", "you", "our", "are",
    "was", "were", "has", "had", "not", "but", "can", "all", "any", "per", "who", "what", "when",
    "where", "how", "more", "most", "very", "also", "into", "over", "under", "about", "across",
    "ability", "experience", "years", "year", "work", "working", "team", "teams", "role", "position",
    "company", "skills", "skill", "strong", "excellent", "good", "required", "preferred", "plus",
    "responsibilities", "requirements", "qualifications", "benefits", "apply", "candidate", "ideal",
    "looking", "seeking", "join", "help", "build", "building", "using", "used", "manage", "managing",
    "support", "supporting", "ensure", "ensuring", "including", "within", "through", "between",
    "full", "time", "part", "remote", "hybrid", "onsite", "salary", "competitive", "opportunity",
    "equal", "employer", "must", "should", "would", "could", "their", "they", "them", "been",
    "being", "make", "making", "other", "such", "both", "each", "well", "high", "level", "new",
    "day", "days", "week", "month", "global", "local", "based", "location", "job", "jobs", "career",
    "description", "summary", "profile", "education", "projects", "certifications", "languages",
    "united", "arab", "emirates", "dubai", "abu", "dhabi", "riyadh", "saudi", "london", "germany",
    "engineering", "solutions", "customers", "clients", "business", "enterprise", "platform",
}


def extract_canonical_skills(text: str) -> List[str]:
    if not text:
        return []
    found: List[str] = []
    seen: Set[str] = set()
    lower_text = text.lower()
    for low_sk, canon in _SKILL_LOWER_TO_CANONICAL.items():
        pattern = r"(?<![a-z0-9])" + re.escape(low_sk) + r"(?![a-z0-9])"
        if re.search(pattern, lower_text):
            if canon not in seen:
                seen.add(canon)
                found.append(canon)
    return found


def extract_dynamic_keywords(text: str, top_k: int = 14) -> List[str]:
    if not text:
        return []
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9+#/.-]{2,}", text)
    counts: Counter = Counter()
    display_map: Dict[str, str] = {}
    for tok in tokens:
        clean = tok.strip(".,;:/-")
        low = clean.lower()
        if len(low) < 3 or low in STOPWORDS or low.isdigit():
            continue
        counts[low] += 1
        if low not in display_map:
            display_map[low] = clean
    return [display_map[k] for k, _ in counts.most_common(top_k)]


def detect_profession_domain(text: str, skills: List[str]) -> str:
    lower_skills = {s.lower() for s in skills}
    lower_text = (text or "").lower()
    best_domain = "General"
    best_score = 0
    for domain, dom_skills in DOMAIN_SKILLS.items():
        score = 0
        for sk in dom_skills:
            sl = sk.lower()
            if sl in lower_skills:
                score += 3
            elif re.search(r"(?<![a-z0-9])" + re.escape(sl) + r"(?![a-z0-9])", lower_text):
                score += 1
        if score > best_score:
            best_score = score
            best_domain = domain
    return best_domain if best_score >= 2 else "General"


def extract_job_skills(title: str, description: str, tags: List[str], company: str = "") -> Tuple[List[str], List[str]]:
    """Extract required skills while excluding the hiring company's own brand name."""
    company_tokens = {w.lower() for w in re.findall(r"[a-zA-Z0-9]+", company or "") if len(w) >= 3}
    combined = f"{title} {' '.join(tags)} {description}"
    canon = extract_canonical_skills(combined)
    seen = {s.lower() for s in canon}
    for t in tags:
        t_clean = t.strip()
        tl = t_clean.lower()
        if t_clean and len(t_clean) <= 32 and tl not in seen and tl not in company_tokens and tl not in STOPWORDS:
            # Keep meaningful skill/category tags only
            if tl in _SKILL_LOWER_TO_CANONICAL or len(t_clean.split()) <= 2:
                canon.append(t_clean)
                seen.add(tl)
    dyn = [
        kw
        for kw in extract_dynamic_keywords(combined, top_k=12)
        if kw.lower() not in seen and kw.lower() not in company_tokens
    ]
    return canon, dyn


def skill_is_satisfied(req_skill: str, prof_skills_lower: Set[str], prof_blob_lower: str) -> bool:
    low = req_skill.lower()
    if low in prof_skills_lower:
        return True
    if re.search(r"(?<![a-z0-9])" + re.escape(low) + r"(?![a-z0-9])", prof_blob_lower):
        return True
    # Check multi-profession synonym/equivalence graph
    equivs = SKILL_EQUIVALENTS.get(low, set())
    if equivs & prof_skills_lower:
        return True
    for eq in equivs:
        if re.search(r"(?<![a-z0-9])" + re.escape(eq) + r"(?![a-z0-9])", prof_blob_lower):
            return True
    return False
