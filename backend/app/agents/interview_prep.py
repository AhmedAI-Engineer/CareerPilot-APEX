from __future__ import annotations
import re
from typing import Dict, List, Optional
from ..models import CandidateProfile, InterviewPrepPack, InterviewQuestion, JobListing, MockAnswerEvalResponse
from ..services.llm_client import llm_client
from ..services.sanitizer import sanitize_untrusted_text


async def build_interview_prep(
    profile: CandidateProfile,
    job: JobListing,
    missing_skills: List[str] | None = None,
    user_keys: Optional[Dict[str, str]] = None,
) -> InterviewPrepPack:
    safe_desc, _, _ = sanitize_untrusted_text(job.description)
    gaps = missing_skills or []
    top_skills = ", ".join(profile.skills[:4]) or profile.profession_domain

    questions: List[InterviewQuestion] = [
        InterviewQuestion(
            category="Technical / Role",
            question=f"Walk through a real project where you used {top_skills} to deliver a measurable outcome relevant to {job.title}.",
            why_asked="Validates practical hands-on depth rather than surface familiarity.",
            coaching_tip="Use STAR: Situation -> Task -> Your Exact Action -> Measurable Result.",
        ),
        InterviewQuestion(
            category="Behavioral",
            question="Tell me about a tough deadline or unexpected failure in your work. How did you resolve it and communicate with your team?",
            why_asked="Assesses ownership, calm root-cause analysis, and teamwork.",
            coaching_tip="Spend 60% of your answer on the exact decision you made and the lasting safeguard you added.",
        ),
        InterviewQuestion(
            category="Company / Strategy",
            question=f"What would be your top 3 priorities during your first 90 days as {job.title} at {job.company}?",
            why_asked="Shows role readiness and business impact thinking.",
            coaching_tip="Days 1-30: Learn systems & stakeholders. Days 31-60: Deliver a quick win. Days 61-90: Scale & measure KPIs.",
        ),
    ]
    if gaps:
        gap_str = ", ".join(gaps[:2])
        questions.append(
            InterviewQuestion(
                category="Skill Gap",
                question=f"This role mentions {gap_str}. How do your adjacent strengths help you ramp up quickly here?",
                why_asked="Directly explores missing skills on your match report.",
                coaching_tip=f"Never bluff. State your real level with {gap_str}, link it to a closely related tool you mastered quickly, and share your concrete learning plan.",
            )
        )

    company_brief = f"{job.company} is hiring for {job.title} ({job.location}, {job.work_mode}). Key priorities: {', '.join(job.tags[:6]) or job.profession_domain}."
    neg_tips = [
        f"Benchmark market pay for {job.title} ({profile.years_experience} yr level) in {job.country} before quoting numbers.",
        "Evaluate total compensation: base salary, housing/relocation/visa allowance, bonus, insurance, and learning budget.",
        "Ask for 24-48 hours to review any written offer respectfully before countering with quantified value.",
    ]

    llm_res, _ = await llm_client.complete_json(
        "Return JSON: {company_brief, questions: [{category, question, why_asked, coaching_tip}], negotiation_tips: []}.",
        f"Domain: {profile.profession_domain}; Exp: {profile.years_experience}y; Skills: {', '.join(profile.skills[:10])}\nJob: {job.title} at {job.company} ({job.location})\nJD: {safe_desc[:1200]}",
        user_keys=user_keys,
    )
    if isinstance(llm_res, dict):
        company_brief = str(llm_res.get("company_brief") or company_brief)
        if isinstance(llm_res.get("negotiation_tips"), list) and llm_res["negotiation_tips"]:
            neg_tips = [str(x) for x in llm_res["negotiation_tips"][:5]]
        if isinstance(llm_res.get("questions"), list) and llm_res["questions"]:
            valid_cats = {"Technical / Role", "Behavioral", "Skill Gap", "Company / Strategy"}
            parsed_q = [
                InterviewQuestion(
                    category=q.get("category") if q.get("category") in valid_cats else "Technical / Role",
                    question=str(q.get("question")),
                    why_asked=str(q.get("why_asked", "Evaluates role readiness.")),
                    coaching_tip=str(q.get("coaching_tip", "Use concrete metrics and STAR framing.")),
                )
                for q in llm_res["questions"][:5] if isinstance(q, dict) and q.get("question")
            ]
            if parsed_q:
                questions = parsed_q

    return InterviewPrepPack(
        job_id=job.id, job_title=job.title, company=job.company, company_brief=company_brief,
        questions=questions, negotiation_tips=neg_tips,
        checklist=[
            f"Re-read your tailored CV so every date and number is fresh before speaking with {job.company}.",
            "Prepare 3 smart questions about team KPIs and what success looks like in the first 6 months.",
            "Test audio, lighting, and internet 15 minutes early.",
            "Send a concise thank-you email within 24 hours referencing one topic discussed.",
        ],
    )


def evaluate_mock_answer(question: str, answer: str, skills: List[str]) -> MockAnswerEvalResponse:
    text = (answer or "").strip()
    words = text.split()
    low = text.lower()
    has_s = bool(re.search(r"\b(when|during|at\s+my|in\s+my|while\s+working|project|team|hospital|client|class)\b", low))
    has_t = bool(re.search(r"\b(goal|needed\s+to|responsible|challenge|problem|issue|target|deadline|task)\b", low))
    has_a = bool(re.search(r"\b(i\s+(built|led|created|designed|managed|organized|implemented|resolved|trained|improved|coordinated|analyzed|taught|treated))\b", low))
    has_r = bool(re.search(r"(\d+%|\$\d+|€\d+|£\d+|\b(reduced|increased|improved|saved|achieved|delivered|resulted|passed|resolved)\b)", low))
    star = {"Situation": has_s, "Task": has_t, "Action": has_a, "Result": has_r}
    score = 35 + (15 if len(words) >= 35 else (8 if len(words) >= 18 else 0)) + sum(12 for ok in star.values() if ok)
    skill_hits = [s for s in skills[:10] if s.lower() in low]
    score = min(98, max(20, score + min(10, len(skill_hits) * 4)))
    strengths = []
    improvements = []
    if has_a:
        strengths.append("Clearly highlighted your personal action and ownership.")
    else:
        improvements.append("Use active first-person verbs ('I built...', 'I solved...') to clarify YOUR exact contribution.")
    if has_r:
        strengths.append("Included a clear outcome or measurable result.")
    else:
        improvements.append("Add a measurable Result (e.g., '% faster', 'hours saved', 'accuracy improved').")
    if len(words) < 35:
        improvements.append("Expand to 4–6 sentences (~60 seconds spoken) so the story feels complete.")
    else:
        strengths.append("Strong answer length — detailed without rambling.")
    if not has_s:
        improvements.append("Open with 1 short sentence setting the Situation/context.")
    if skill_hits:
        strengths.append(f"Wove in verified profile skills: {', '.join(skill_hits[:4])}.")
    verdict = "Interview-Ready Strong Answer" if score >= 80 else ("Solid Draft — Polish Metrics" if score >= 60 else "Needs More Structure (Use STAR)")
    return MockAnswerEvalResponse(score=score, verdict=verdict, strengths=strengths or ["Clear start."], improvements=improvements or ["Practice speaking smoothly under 90s."], star_checklist=star)
