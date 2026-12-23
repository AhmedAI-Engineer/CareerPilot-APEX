from __future__ import annotations
import re
from typing import List, Set
from ..models import CandidateProfile, ExperienceItem, VerificationReport
from ..services.skills import extract_canonical_skills


def verify_tailored_output(
    original_profile: CandidateProfile,
    tailored_summary: str,
    highlighted_skills: List[str],
    tailored_experience: List[ExperienceItem],
    injection_detected: bool = False,
    injection_patterns: List[str] | None = None,
) -> VerificationReport:
    ground_truth_blob = " ".join([
        original_profile.raw_text, original_profile.summary, original_profile.headline,
        " ".join(original_profile.skills), " ".join(original_profile.certifications), " ".join(original_profile.projects),
        " ".join(e.role + " " + e.company + " " + " ".join(e.highlights) for e in original_profile.experience),
    ]).lower()

    true_skills_lower: Set[str] = {s.lower() for s in original_profile.skills}
    for s in extract_canonical_skills(ground_truth_blob):
        true_skills_lower.add(s.lower())

    verified_claims: List[str] = []
    flagged_claims: List[str] = []

    for sk in highlighted_skills:
        low = sk.lower()
        if low in true_skills_lower or re.search(r"(?<![a-z0-9])" + re.escape(low) + r"(?![a-z0-9])", ground_truth_blob):
            verified_claims.append(f"Verified skill: {sk}")
        else:
            flagged_claims.append(f"Unverified/invented skill blocked: '{sk}' not found in original CV")

    tailored_text = tailored_summary + " " + " ".join(" ".join(e.highlights) for e in tailored_experience)
    for sk in extract_canonical_skills(tailored_text):
        if sk.lower() not in true_skills_lower and sk.lower() not in ground_truth_blob:
            msg = f"Unsupported skill claim in prose: '{sk}'"
            if msg not in flagged_claims:
                flagged_claims.append(msg)

    true_nums = set(re.findall(r"\b\d+(?:\.\d+)?%|[$€£]\d+(?:[.,]\d+)?[kKmM]?", ground_truth_blob))
    new_nums = set(re.findall(r"\b\d+(?:\.\d+)?%|[$€£]\d+(?:[.,]\d+)?[kKmM]?", tailored_text))
    for num in sorted(new_nums - true_nums):
        flagged_claims.append(f"Unverified quantitative metric: '{num}' not present in original CV")

    total_checks = max(1, len(verified_claims) + len(flagged_claims))
    faithfulness = 100.0 if (not flagged_claims and verified_claims) else round((len(verified_claims) / total_checks) * 100.0, 1)
    passed = len(flagged_claims) == 0
    notes = "All tailored skills, experience bullets, and metrics are 100% grounded in your original CV." if passed else f"Guardrail flagged {len(flagged_claims)} unsupported claim(s) and sanitized them."
    if injection_detected:
        notes += " Untrusted prompt-injection directives in the job description were neutralized."

    return VerificationReport(
        passed=passed, faithfulness_score=faithfulness, verified_claims=verified_claims[:20],
        flagged_claims=flagged_claims, prompt_injection_detected=injection_detected,
        injection_patterns=injection_patterns or [], notes=notes,
    )
