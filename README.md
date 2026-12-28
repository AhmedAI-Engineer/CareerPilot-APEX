# CareerPilot APEX v6.0 — Autonomous AI Career Copilot & Exact ATS OS

**Live demo:** [careerpilot-apex.vercel.app](https://careerpilot-apex.vercel.app) · [Portfolio](https://ahmedai-engineer.github.io/)

> The live demo runs the frontend and the FastAPI backend on Vercel. Demo data is stored in temporary storage and can reset, so use the Docker setup below for persistent data.

Commercial-grade, multi-tenant AI Career SaaS platform unifying **Jobscan + Teal + Rezi + Simplify + Careerflow + Jobright.ai** into one cohesive operating system.

## Flagship Capabilities in v6.0 APEX
- **6-Vendor Exact ATS Simulator & Keyword Frequency Matrix (`3. Exact ATS Scanner`):**
  - Simulates **Workday**, **Oracle Taleo**, **Greenhouse**, **Lever**, **Ashby**, and **iCIMS** parsing rules & compatibility scores.
  - 6-Dimension Exact Match Breakdown (**Hard Skills 40%**, **Experience & Seniority 18%**, **Title Alignment 14%**, **ATS Parseability 12%**, **Quantified Impact 10%**, **Soft Skills 6%**).
  - Exact vs. Semantic Synonym vs. Missing Keyword Frequency Matrix + **1-Click Ethical Bullet Quantifier & Rewriter**.
- **20+ Live Job Channels & Direct Employer Careers URL Scanner (`2. Live Job Radar`):**
  - **16+ Keyless Live Channels Out-of-the-Box:** Greenhouse (16+ unicorns), Ashby (10+ AI leaders), Lever, Workable, SmartRecruiters, Recruitee, WeWorkRemotely Live RSS, WorkingNomads Open API, YC / HackerNews Official API, Remotive, Jobicy, Himalayas, Arbeitnow EU, RemoteOK, The Muse, and 15+ Verified Regional Employer Portals.
  - **5 Optional Global Aggregators:** JSearch (LinkedIn / Indeed / Glassdoor), SerpAPI (Google Jobs / Bayt), Jooble (60+ Countries), Adzuna, and Findwork.dev.
  - **Direct Employer URL Scanner:** Paste any `company.com/careers` URL to auto-discover embedded ATS feeds or Schema.org `JobPosting` JSON-LD.
- **Universal 8-Provider AI & Open-Source LLM Router (`7. AI & API Hub`):**
  - Supports **Google Gemini 2.5 Flash**, **Groq (Llama 3.3 70B)**, **DeepSeek (V3 / R1)**, **xAI Grok-2**, **OpenRouter (300+ Free & Open-Source Models)**, **Cerebras Wafer-Scale**, **HuggingFace Serverless (Qwen 2.5 72B)**, **Local Ollama**, plus an instant deterministic zero-cost engine.
- **Zero-Fabrication CV Tailor, 3 ATS PDF Styles & STAR Interview Coach (`4. AI Tailor & Coach`):**
  - Every tailored resume is verified against ground-truth CV facts (`FabricationVerifierAgent` + prompt-injection sanitizer).
  - Export single-column ATS-compliant PDFs in **Executive Modern**, **Silicon Valley Tech**, or **Classic Harvard Serif**.
- **Personal SMTP Outreach, Kanban CRM, IMAP Inbox Sync & Chrome Autofill Extension:**
  - Send throttled outreach emails with tailored PDFs attached, auto-sync application confirmations via IMAP, and autofill Workday/Greenhouse/Lever/Ashby forms with the included Manifest V3 Chrome Extension.

## Quick Start (Windows)
1. Open the `careerpilot` folder in your terminal or VS Code.
2. Run **`setup.bat`** once to install the Python virtual environment and React dependencies.
3. Run **`start.bat`** to launch both the FastAPI Backend (`http://127.0.0.1:8000`) and React Vite UI (`http://localhost:5173`).
## Quick Access (Local Run)
After running `start.bat`, click to open:
- **Web Interface:** [Open CareerPilot UI](http://localhost:5173)
- **API Documentation (Swagger):** [Open FastAPI Docs](http://127.0.0.1:8000/docs)
- 
