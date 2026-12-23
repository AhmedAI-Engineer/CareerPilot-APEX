from __future__ import annotations
from typing import Dict, List, Optional
from ..models import CandidateProfile, LinkedInOptimizationResult
from ..services.llm_client import llm_client


async def optimize_linkedin_profile(
    profile: CandidateProfile,
    target_role: str = "",
    user_keys: Optional[Dict[str, str]] = None,
) -> LinkedInOptimizationResult:
    """
    Careerflow + Jobright inspired optimizer:
      - Generates a recruiter-searchable LinkedIn Headline (<= 220 chars).
      - Writes an engaging first-person LinkedIn 'About' section grounded in real CV facts.
      - Suggests top 15 LinkedIn SEO skills and an insider referral request message.
    """
    role = (target_role or profile.headline or profile.profession_domain).strip()
    top_skills = profile.skills[:15]
    top_3 = " | ".join(top_skills[:4]) if top_skills else profile.profession_domain

    headline = f"{role} | {top_3} | {profile.years_experience}+ Yr(s) Experience"[:218]
    exp_highlight = ""
    if profile.experience and profile.experience[0].highlights:
        exp_highlight = f" Most recently at {profile.experience[0].company or 'my current team'}, {profile.experience[0].highlights[0]}"

    about = (
        f"I am a {role} with {profile.years_experience}+ year(s) of hands-on experience in {profile.profession_domain}. "
        f"My core focus is delivering measurable outcomes using {', '.join(top_skills[:6]) or profile.profession_domain}.{exp_highlight}\n\n"
        f"Core Strengths: {', '.join(top_skills[:10]) or role}.\n\n"
        f"Open to connecting with hiring leaders, peers, and teams building impactful products and services. "
        f"Feel free to reach out directly here or at {profile.email or 'my profile links'}."
    )
    referral_template = (
        f"Hi [First Name], I noticed you work at [Company] and saw the opening for {role}. "
        f"With {profile.years_experience}+ yr(s) in {profile.profession_domain} ({', '.join(top_skills[:3])}), "
        f"I believe my background is a strong fit. Would you be open to a quick 2-minute look at my resume or pointing me to the right hiring manager? Thank you!"
    )

    checklist: List[str] = [
        "Set your LinkedIn Headline to include your target job title + top 3 searchable skills.",
        "Turn ON 'Open to Work' (Recruiters Only) for your exact target countries and work modes.",
        "Pin 2–3 measurable achievements or portfolio links in your Featured section.",
        "Add your top 15 verified skills below to the LinkedIn Skills section so recruiter Boolean searches find you.",
    ]

    llm_res, _ = await llm_client.complete_json(
        "Return JSON with keys: headline (<=220 chars), about (2 short paragraphs, strictly truthful), referral_template (2 sentences).",
        f"Candidate: {profile.full_name}, {profile.years_experience} yr exp, Domain: {profile.profession_domain}\n"
        f"Target Role: {role}\nVerified Skills: {', '.join(top_skills)}\nSummary: {profile.summary}",
        user_keys=user_keys,
    )
    if isinstance(llm_res, dict):
        headline = str(llm_res.get("headline") or headline)[:220]
        about = str(llm_res.get("about") or about).strip()
        referral_template = str(llm_res.get("referral_template") or referral_template).strip()

    # Deterministic SEO profile score
    seo_score = 50 + min(25, len(top_skills) * 2) + (15 if profile.experience else 0) + (10 if profile.certifications or profile.projects else 0)
    return LinkedInOptimizationResult(
        seo_score=min(98, seo_score),
        headline=headline,
        about_section=about,
        featured_skills=top_skills,
        referral_template=referral_template,
        checklist=checklist,
    )
