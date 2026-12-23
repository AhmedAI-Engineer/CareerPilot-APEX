from __future__ import annotations
import math
import re
from collections import Counter
from typing import Dict, List, Set, Tuple
from ..models import CandidateProfile, JobListing, MatchResult, SearchPreferences, SkillGapStep
from ..services.ats_simulator import (
    compute_match_grade,
    evaluate_cv_impact_and_parseability,
    evaluate_soft_skills_alignment,
)
from ..services.experience_engine import evaluate_experience_fit, job_matches_countries
from ..services.skills import STOPWORDS, extract_job_skills, skill_is_satisfied


def _tokenize(text: str) -> List[str]:
    words = re.findall(r"[a-zA-Z0-9+#]{2,}", (text or "").lower())
    return [w for w in words if w not in STOPWORDS and not w.isdigit()]


def _calibrated_overlap(prof_tokens: List[str], job_tokens: List[str], idf: Dict[str, float]) -> float:
    if not prof_tokens or not job_tokens:
        return 0.0
    p_set = set(prof_tokens)
    j_counts = Counter(job_tokens)
    top_terms = sorted(j_counts.keys(), key=lambda w: j_counts[w] * idf.get(w, 1.0), reverse=True)[:25]
    total_w = sum(idf.get(w, 1.0) for w in top_terms)
    matched_w = sum(idf.get(w, 1.0) for w in top_terms if w in p_set)
    if total_w <= 0:
        return 0.0
    ratio = matched_w / total_w
    return min(1.0, math.pow(ratio, 0.58))


def _title_alignment(job_title: str, profile: CandidateProfile, prefs: SearchPreferences) -> float:
    targets = list(prefs.target_titles)
    if profile.headline:
        targets.extend(re.split(r"[|/,—-]", profile.headline))
    for exp in profile.experience[:2]:
        if exp.role:
            targets.append(exp.role)
    jt_tokens = set(_tokenize(job_title))
    if not jt_tokens or not targets:
        return 0.65
    best = 0.0
    for t in targets:
        tt = set(_tokenize(t))
        if not tt:
            continue
        inter = len(jt_tokens & tt)
        if inter > 0:
            ratio = inter / max(1, min(len(jt_tokens), len(tt)))
            best = max(best, ratio)
    jl = job_title.lower()
    if best < 0.5 and any(k in jl for k in ("ai", "ml", "machine learning", "computer vision", "data", "llm")) and profile.profession_domain == "AI / Software / Data":
        best = max(best, 0.72)
    return round(min(1.0, max(0.20, best)), 3)


def _estimate_market_salary(job: JobListing) -> str:
    if job.salary_text:
        return job.salary_text
    country = (job.country or "").lower()
    tier = job.seniority_tier
    is_tech = job.profession_domain in ("AI / Software / Data", "Finance & Accounting", "Engineering & Construction")
    if "uae" in country:
        bands = {"intern": "AED 6k–10k/mo", "entry": "AED 14k–24k/mo", "mid": "AED 22k–36k/mo", "senior": "AED 35k–55k/mo", "lead": "AED 50k–80k/mo"}
        return f"Est. {bands.get(tier, 'AED 16k–28k/mo')} (Tax-Free)"
    if "saudi" in country:
        bands = {"intern": "SAR 7k–11k/mo", "entry": "SAR 15k–25k/mo", "mid": "SAR 24k–40k/mo", "senior": "SAR 38k–60k/mo", "lead": "SAR 55k–90k/mo"}
        return f"Est. {bands.get(tier, 'SAR 18k–32k/mo')} (Tax-Free)"
    if "united kingdom" in country:
        bands = {"intern": "£26k–£34k/yr", "entry": "£42k–£65k/yr", "mid": "£62k–£90k/yr", "senior": "£85k–£125k/yr", "lead": "£115k–£165k/yr"}
        return f"Est. {bands.get(tier, '£52k–£82k/yr')}"
    if "germany" in country or "europe" in country or "netherlands" in country:
        bands = {"intern": "€28k–€38k/yr", "entry": "€52k–€72k/yr", "mid": "€70k–€96k/yr", "senior": "€92k–€130k/yr", "lead": "€120k–€165k/yr"}
        return f"Est. {bands.get(tier, '€60k–€88k/yr')}"
    base_mult = 1.15 if is_tech else 0.90
    usd = {
        "intern": (45, 70),
        "entry": (75, 115),
        "mid": (105, 150),
        "senior": (140, 195),
        "lead": (180, 250),
    }.get(tier, (85, 135))
    return f"Est. ${int(usd[0]*base_mult)}k – ${int(usd[1]*base_mult)}k / yr"


def rank_jobs(
    profile: CandidateProfile,
    jobs: List[JobListing],
    prefs: SearchPreferences,
) -> Tuple[List[MatchResult], int, int]:
    """
    LinkedIn-grade strict filtering + 6-dimension exact ATS & competency scoring.
    """
    if not jobs:
        return [], 0, 0

    filtered_out_country = 0
    filtered_out_experience = 0
    eligible: List[Tuple[JobListing, float, str]] = []

    for job in jobs:
        if prefs.work_modes and job.work_mode not in prefs.work_modes:
            filtered_out_country += 1
            continue

        if prefs.strict_country_filter:
            if not job_matches_countries(
                job_country=job.country,
                job_location=job.location,
                job_work_mode=job.work_mode,
                selected_countries=prefs.countries,
                include_worldwide_remote=prefs.include_worldwide_remote,
            ):
                filtered_out_country += 1
                continue

        exp_ok, exp_score, exp_label = evaluate_experience_fit(
            candidate_years=profile.years_experience,
            job_min_years=job.min_years_required,
            job_tier=job.seniority_tier,
            filter_mode=prefs.experience_level,
            strict=prefs.strict_experience_filter,
            max_years_above=prefs.max_years_above_cv,
        )
        if not exp_ok:
            filtered_out_experience += 1
            continue

        eligible.append((job, exp_score, exp_label))

    if not eligible:
        return [], filtered_out_country, filtered_out_experience

    profile_blob = " ".join(
        [
            profile.headline,
            profile.profession_domain,
            profile.summary,
            " ".join(profile.skills),
            " ".join(profile.certifications),
            " ".join(e.role + " " + " ".join(e.highlights) for e in profile.experience),
            " ".join(profile.projects),
        ]
    )
    prof_tokens = _tokenize(profile_blob)
    prof_skills_lower: Set[str] = {s.lower() for s in profile.skills}
    prof_blob_lower = profile_blob.lower()

    parseability_score, impact_score, _, _ = evaluate_cv_impact_and_parseability(profile)

    job_docs = [_tokenize(f"{j.title} {' '.join(j.tags)} {j.description}") for j, _, _ in eligible]
    all_docs = [prof_tokens] + job_docs
    n_docs = len(all_docs)
    df: Counter = Counter()
    for d in all_docs:
        for w in set(d):
            df[w] += 1
    idf = {w: math.log((n_docs + 1) / (cnt + 1)) + 1.0 for w, cnt in df.items()}

    results: List[MatchResult] = []
    for (job, exp_score, exp_label), j_tokens in zip(eligible, job_docs):
        canon_req, dyn_req = extract_job_skills(job.title, job.description, job.tags, company=job.company)
        req_pool = canon_req if len(canon_req) >= 3 else (canon_req + dyn_req[:6])

        matched: List[str] = []
        synonym_hits: List[str] = []
        missing: List[str] = []
        for sk in req_pool:
            low = sk.lower()
            is_exact = low in prof_skills_lower or bool(
                re.search(r"(?<![a-z0-9])" + re.escape(low) + r"(?![a-z0-9])", prof_blob_lower)
            )
            if is_exact:
                matched.append(sk)
            elif skill_is_satisfied(sk, prof_skills_lower, prof_blob_lower):
                matched.append(sk)
                synonym_hits.append(sk)
            else:
                missing.append(sk)

        raw_skill_ratio = (len(matched) / max(1, len(req_pool))) if req_pool else 0.65
        skill_score = min(1.0, math.pow(raw_skill_ratio, 0.72)) if raw_skill_ratio > 0 else 0.15

        if profile.profession_domain != "General" and job.profession_domain != "General":
            if profile.profession_domain == job.profession_domain:
                skill_score = min(1.0, skill_score * 1.08 + 0.05)
            else:
                skill_score = skill_score * 0.55

        title_score = _title_alignment(job.title, profile, prefs)
        sem_score = _calibrated_overlap(prof_tokens, j_tokens, idf)
        soft_score, _ = evaluate_soft_skills_alignment(prof_blob_lower, f"{job.title} {job.description}".lower())

        raw_total = (0.45 * skill_score) + (0.25 * exp_score) + (0.20 * title_score) + (0.10 * sem_score)
        if prefs.visa_sponsorship and job.visa_sponsorship:
            raw_total = min(0.99, raw_total + 0.04)

        total_pct = round(min(98.5, max(18.0, raw_total * 100.0)), 1)
        if total_pct < prefs.min_match_score:
            continue

        hard_pct = round(skill_score * 100.0, 1)
        reasons: List[str] = []
        if matched:
            syn_note = f" (incl. {len(synonym_hits)} synonym-verified)" if synonym_hits else ""
            reasons.append(f"Hard-skill alignment ({len(matched)}/{max(1, len(req_pool))}{syn_note}): {', '.join(matched[:6])}.")
        reasons.append(f"Experience fit: {exp_label} (your CV: {profile.years_experience} yr(s)).")
        if title_score >= 0.6:
            reasons.append(f"Role title directly matches your career track ({profile.headline or profile.profession_domain}).")
        if job.visa_sponsorship:
            reasons.append("Listing highlights visa sponsorship / relocation support.")

        roadmap = [
            SkillGapStep(
                skill=msk,
                priority="high" if idx < 2 else "medium",
                estimated_boost=6 if idx == 0 else (4 if idx == 1 else 3),
                suggestion=f"Highlight verified experience or add a portfolio proof-point in {msk} to lift ATS score by ~+{6 if idx == 0 else (4 if idx == 1 else 3)}%.",
            )
            for idx, msk in enumerate(missing[:3])
        ]

        results.append(
            MatchResult(
                job=job,
                total_score=total_pct,
                skill_score=hard_pct,
                experience_score=round(exp_score * 100.0, 1),
                title_score=round(title_score * 100.0, 1),
                semantic_score=round(sem_score * 100.0, 1),
                hard_skills_score=hard_pct,
                soft_skills_score=soft_score,
                ats_parseability_score=parseability_score,
                impact_metrics_score=impact_score,
                match_grade=compute_match_grade(total_pct),
                salary_benchmark=_estimate_market_salary(job),
                experience_fit_label=exp_label,
                matched_skills=matched[:12],
                synonym_skills=synonym_hits[:6],
                missing_skills=missing[:8],
                reasons=reasons,
                skill_gap_roadmap=roadmap,
            )
        )

    results.sort(key=lambda r: r.total_score, reverse=True)
    return results[: prefs.max_jobs], filtered_out_country, filtered_out_experience
