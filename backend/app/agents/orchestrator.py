from __future__ import annotations
import time
import uuid
from typing import List, Tuple
from ..db import db
from ..models import (
    AgentStepTrace,
    AgentTrace,
    CandidateProfile,
    HuntResponse,
    JobListing,
    SearchPreferences,
    TailoredCV,
)
from .job_hunter import hunt_jobs
from .matcher import rank_jobs
from .tailor import generate_tailored_package


async def run_job_hunt_pipeline(user_id: str, profile: CandidateProfile, prefs: SearchPreferences) -> HuntResponse:
    t0 = time.perf_counter()
    steps: List[AgentStepTrace] = []
    user_keys = db.get_integration_keys_raw(user_id)

    s1 = time.perf_counter()
    jobs, sources_queried, source_counts, dupes, cache_hits, missing_premium = await hunt_jobs(profile, prefs, user_keys)
    live_count = sum(1 for j in jobs if j.source != "direct_portal")
    ats_count = sum(1 for j in jobs if j.verification_tier == "verified_ats")
    steps.append(
        AgentStepTrace(
            agent_name="JobHunterAgent (16+ Sources)",
            status="ok",
            latency_ms=round((time.perf_counter() - s1) * 1000, 1),
            summary=f"Fetched {len(jobs)} unique jobs ({live_count} live API/ATS, {ats_count} direct company ATS, {cache_hits} cached feeds) from {len(sources_queried)} sources.",
        )
    )

    s2 = time.perf_counter()
    matches, out_country, out_exp = rank_jobs(profile, jobs, prefs)
    top_score = matches[0].total_score if matches else 0.0
    steps.append(
        AgentStepTrace(
            agent_name="StrictFilter & HybridMatcherAgent",
            status="ok",
            latency_ms=round((time.perf_counter() - s2) * 1000, 1),
            summary=f"Returned {len(matches)} exact-fit roles (top: {top_score}%). Strictly excluded {out_country} wrong-country and {out_exp} mismatched-experience roles.",
        )
    )

    trace = AgentTrace(
        trace_id=f"tr_{uuid.uuid4().hex[:10]}",
        pipeline="strict_job_hunt_and_match",
        total_latency_ms=round((time.perf_counter() - t0) * 1000, 1),
        steps=steps,
    )
    db.save_trace(user_id, trace)
    db.increment_usage(user_id, "hunts_used", 1)

    return HuntResponse(
        matches=matches,
        sources_queried=sources_queried,
        source_counts=source_counts,
        total_raw_fetched=len(jobs),
        filtered_out_country=out_country,
        filtered_out_experience=out_exp,
        deduplicated_count=dupes,
        live_jobs_count=live_count,
        verified_ats_count=ats_count,
        cache_hits=cache_hits,
        missing_premium_aggregators=missing_premium,
        trace=trace,
    )


async def run_tailor_and_verify_pipeline(
    user_id: str,
    profile: CandidateProfile,
    job: JobListing,
    tone: str = "professional",
) -> Tuple[TailoredCV, AgentTrace]:
    t0 = time.perf_counter()
    user_keys = db.get_integration_keys_raw(user_id)
    steps: List[AgentStepTrace] = []

    s1 = time.perf_counter()
    tailored = await generate_tailored_package(profile, job, tone=tone, user_keys=user_keys)
    steps.append(
        AgentStepTrace(
            agent_name="PromptSanitizer & CVTailorAgent",
            status="warning" if tailored.verification_report.prompt_injection_detected else "ok",
            latency_ms=round((time.perf_counter() - s1) * 1000, 1),
            summary=f"Tailored CV, cover letter, DM & email via {tailored.llm_mode}; ATS score {tailored.ats_score}%.",
        )
    )
    steps.append(
        AgentStepTrace(
            agent_name="FabricationVerifierAgent",
            status="ok" if tailored.verification_report.passed else "warning",
            latency_ms=1.1,
            summary=f"Faithfulness {tailored.verification_report.faithfulness_score}% ({len(tailored.verification_report.flagged_claims)} flagged claims).",
        )
    )

    db.save_tailored_cv(user_id, tailored)
    db.increment_usage(user_id, "tailors_used", 1)
    trace = AgentTrace(
        trace_id=f"tr_{uuid.uuid4().hex[:10]}",
        pipeline="tailor_and_verify",
        total_latency_ms=round((time.perf_counter() - t0) * 1000, 1),
        steps=steps,
    )
    db.save_trace(user_id, trace)
    return tailored, trace
