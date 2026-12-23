import asyncio
import pathlib
import tempfile
from app.agents.cv_parser import SAMPLE_CVS, parse_cv_text
from app.agents.job_hunter import _build_regional_portals, _enrich_listing
from app.agents.matcher import rank_jobs
from app.agents.tailor import generate_tailored_package
from app.db import Database
from app.models import SearchPreferences
from app.services.company_scanner import _extract_json_ld_jobs
from app.services.experience_engine import evaluate_experience_fit, job_matches_countries, parse_job_experience
from app.services.pdf_export import render_tailored_cv_pdf


def test_strict_country_filter_blocks_non_uae_jobs():
    # Selecting ONLY UAE MUST reject Bengaluru/India, Munich/Germany, London/UK!
    assert job_matches_countries("UAE", "Dubai, UAE", "hybrid", ["UAE"], False) is True
    assert job_matches_countries("UAE", "Abu Dhabi, United Arab Emirates", "onsite", ["UAE"], False) is True
    assert job_matches_countries("India", "Bengaluru, India (remote)", "remote", ["UAE"], False) is False
    assert job_matches_countries("Germany", "Berlin, Germany", "hybrid", ["UAE"], False) is False
    assert job_matches_countries("Remote / Global", "Worldwide Remote", "remote", ["UAE"], False) is False
    # Only allow Worldwide Remote when user explicitly toggles include_worldwide_remote=True
    assert job_matches_countries("Remote / Global", "Worldwide Remote", "remote", ["UAE"], True) is True


def test_strict_experience_guard_blocks_principal_and_8yr_jobs_for_1yr_candidate():
    min_y, _, tier = parse_job_experience("Principal Technical Support Engineer", "Requires 8+ years experience.")
    assert tier == "lead" and min_y == 8
    ok, _, _ = evaluate_experience_fit(candidate_years=1, job_min_years=min_y, job_tier=tier, filter_mode="auto", strict=True)
    assert ok is False

    min_y2, _, tier2 = parse_job_experience("Junior AI Engineer", "0-2 years of experience in Python and PyTorch.")
    assert tier2 == "entry" and min_y2 == 0
    ok2, score2, _ = evaluate_experience_fit(candidate_years=1, job_min_years=min_y2, job_tier=tier2, filter_mode="auto", strict=True)
    assert ok2 is True and score2 >= 0.95


def test_calibrated_match_score_and_strict_ranking_for_1yr_uae_ai_engineer():
    prof = parse_cv_text(SAMPLE_CVS["ai_engineer"]["text"])
    assert prof.years_experience == 1
    jobs = _build_regional_portals() + [
        _enrich_listing(
            source="greenhouse:databricks", title="Principal AI Engineer", company="Databricks",
            location="Bengaluru, India (remote)", description="Requires 8+ years experience with Databricks and MLOps.",
            apply_url="https://boards.greenhouse.io/databricks", tags=["Databricks", "MLOps"],
            verification_tier="verified_ats", verification_label="Greenhouse",
        ),
        _enrich_listing(
            source="greenhouse:careem", title="Staff AI Architect", company="Careem",
            location="Dubai, UAE", description="Requires 8+ years experience leading AI architecture.",
            apply_url="https://boards.greenhouse.io/careem", tags=["AI", "Python"],
            verification_tier="verified_ats", verification_label="Greenhouse",
        ),
    ]
    prefs = SearchPreferences(countries=["UAE"], strict_country_filter=True, strict_experience_filter=True, experience_level="auto")
    matches, out_country, out_exp = rank_jobs(prof, jobs, prefs)

    # Every single returned job MUST be in UAE and MUST NOT be Principal/Staff/8+ yrs!
    assert len(matches) >= 3
    assert out_country >= 3  # Germany, UK, Saudi, India all strictly excluded
    assert out_exp >= 1      # Staff AI Architect (8+ yrs in Dubai) strictly excluded
    for m in matches:
        assert m.job.country == "UAE"
        assert m.job.seniority_tier not in ("lead", "senior")
    # Top UAE Junior AI Engineer match must score high (>= 80%), NOT 53%!
    assert matches[0].total_score >= 80.0
    assert "Databricks" not in matches[0].missing_skills


def test_company_website_json_ld_job_scanner():
    html = '''<html><head><script type="application/ld+json">
    {"@type":"JobPosting","title":"Junior Python Developer","hiringOrganization":{"name":"DesertTech"},"description":"Build FastAPI services with 1-2 years experience. Apply at careers@deserttech.ae","jobLocation":{"address":{"addressLocality":"Dubai","addressCountry":"UAE"}}}
    </script></head></html>'''
    jobs = _extract_json_ld_jobs(html, "https://deserttech.ae/careers", "DesertTech")
    assert len(jobs) == 1
    assert jobs[0].country == "UAE"
    assert jobs[0].contact_email == "careers@deserttech.ae"


def test_saas_plans_usage_and_pdf_export():
    with tempfile.TemporaryDirectory() as td:
        tdb = Database(pathlib.Path(td) / "saas.db")
        u = tdb.register_user("Ahmad", "ahmad@test.io", "secret123")
        assert tdb.get_usage_status(u.id).plan == "free"
        tdb.set_user_plan(u.id, "pro")
        assert tdb.get_usage_status(u.id).plan == "pro"
        assert tdb.get_usage_status(u.id).outreach_limit >= 99999

    prof = parse_cv_text(SAMPLE_CVS["ai_engineer"]["text"])
    job = _build_regional_portals()[0]
    tailored = asyncio.run(generate_tailored_package(prof, job))
    assert tailored.verification_report.passed is True
    assert tailored.ats_score >= tailored.base_ats_score
    assert tailored.ats_report is not None
    assert len(tailored.ats_report.ats_simulations) == 6
    assert render_tailored_cv_pdf(prof, tailored, template="modern")[:4] == b"%PDF"
    assert render_tailored_cv_pdf(prof, tailored, template="tech")[:4] == b"%PDF"
    assert render_tailored_cv_pdf(prof, tailored, template="harvard")[:4] == b"%PDF"


def test_exact_ats_simulator_and_multi_llm_vault():
    from app.models import IntegrationKeysInput
    from app.services.ats_simulator import rewrite_bullet_ethically, run_exact_ats_scan

    prof = parse_cv_text(SAMPLE_CVS["ai_engineer"]["text"])
    jd = (
        "We are hiring an AI / Machine Learning Engineer with 1-2 years experience in Python, PyTorch, "
        "LangGraph, RAG, FastAPI, Docker, OpenCV, and Kubernetes. Cross-functional collaboration and agile delivery."
    )
    report = run_exact_ats_scan(prof, "AI / Machine Learning Engineer", "ApexLabs", jd)
    assert report.overall_match_score >= 78.0
    assert report.projected_tailored_score > report.overall_match_score
    assert report.exact_matched_count >= 5
    assert any(r.keyword == "Kubernetes" and r.status == "missing" for r in report.keyword_matrix)
    assert len(report.ats_simulations) == 6

    rewritten = asyncio.run(rewrite_bullet_ethically(prof, "Worked on building vision models for medical images", "AI Engineer", ["PyTorch", "OpenCV"]))
    assert len(rewritten.rewritten) > 20

    with tempfile.TemporaryDirectory() as td:
        tdb = Database(pathlib.Path(td) / "vault.db")
        u = tdb.register_user("Sara", "sara@apex.io", "secret123")
        st = tdb.save_integration_keys(
            u.id,
            IntegrationKeysInput(
                deepseek_api_key="sk-ds-test",
                xai_grok_api_key="xai-test",
                openrouter_api_key="sk-or-test",
                preferred_llm="deepseek",
            ),
        )
        assert st.deepseek_connected is True
        assert st.xai_grok_connected is True
        assert st.openrouter_connected is True
        assert st.preferred_llm == "deepseek"
        assert st.active_llm_Count == 3

