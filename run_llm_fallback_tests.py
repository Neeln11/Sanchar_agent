import copy
import io
import json
import os
import socket
import urllib.error
from unittest.mock import patch

import content_brain as cb
import llm_client as lc
import quality_gate as qg

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _http_err(code, body="error", headers=None):
    return urllib.error.HTTPError("https://api.example.com", code, "err", headers or {}, io.BytesIO(body.encode("utf-8")))


def run_llm_fallback_suite():
    results = []
    valid_mp4 = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261204_01_INTL_TOP5.mp4")
    valid_srt = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261204_01_INTL_TOP5.srt")
    with open(os.path.join(BASE_DIR, "Viral_Clips", "Metadata", "v2_episode_1.json"), "r", encoding="utf-8") as f:
        base_spec = json.load(f)
    base_spec["yt_title"] = "Anthropic Investor Warns on AI Human Control #Shorts"
    base_spec["default_audio_language"] = "hi"
    base_spec["story_titles_raw"] = ["Unique valid story for LLM test"]
    base_spec["claim_verifications"] = [{
        "claim": "Anthropic investor warns to keep AI under human control",
        "original_publisher": "bbc.co.uk",
        "canonical_url": "https://www.bbc.co.uk/news/articles/test",
        "source_url": "https://www.bbc.co.uk/news/articles/test",
        "pub_timestamp": "2026-12-06T08:00:00+00:00",
        "verified_at": "2026-12-06T08:05:00+00:00",
        "supporting_evidence": "Anthropic investor warned governments must keep AI under human control.",
        "extraction_method": "article_container",
        "relevance_score": 0.72,
        "entailment": "SUPPORTS",
        "numerical_consistency": "MATCHED",
        "confidence": 0.85,
        "status": "CORROBORATED",
        "numerical_values": [],
    }]
    base_spec["scenes"] = [{"type": "EDITORIAL_CARD", "pill": "WORLD NEWS #1", "heading": "Anthropic investor warns on AI control", "rows": [{"k": "EVENT", "v": "Keep AI under human control"}]}]

    valid_eval_json = json.dumps({
        "hook_engagement_0_5": 4,
        "editorial_originality_0_5": 4,
        "storytelling_0_5": 4,
        "factual_consistency_0_5": 5,
        "weaknesses": ["Minor pacing note"],
        "supporting_reasoning": "Clear Hindi hook and grounded claims.",
        "evaluation_status": "EVALUATED",
    })

    def rec(name, ok, detail=""):
        results.append({"test": name, "ok": bool(ok), "detail": detail})

    # 1. Missing API key
    lc.clear_llm_diagnostics()
    with patch.dict(os.environ, {"GEMINI_API_KEY": "", "GROQ_API_KEY": ""}, clear=False):
        r1 = lc.call_llm_structured("test", max_retries_per_model=1)
    rec("01_missing_api_key", (not r1["ok"]) and all(d["error_category"] == "API_KEY_MISSING" for d in r1["diagnostics"]))

    # 2. Invalid API key (401, no repeated retries on permanent auth failure)
    lc.clear_llm_diagnostics()
    calls_2 = []
    def mock_401(provider, model, prompt_text, api_key, timeout_sec=15.0):
        calls_2.append((provider, model))
        raise _http_err(401, "API key not valid")
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_401):
        r2 = lc.call_llm_structured("test", max_retries_per_model=2)
    rec("02_invalid_api_key", (not r2["ok"]) and r2["error_category"] == "AUTHENTICATION_FAILED" and len(calls_2) == 1, str(calls_2))

    # 3. Unsupported model ID (404 -> tries next model / discovery without retrying 404 on same model)
    lc.clear_llm_diagnostics()
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(404, "model not found")), \
         patch.object(lc, "_discover_gemini_models", return_value=[]):
        r3 = lc.call_llm_structured("test", max_retries_per_model=2)
    rec("03_unsupported_model_id", (not r3["ok"]) and r3["error_category"] == "MODEL_NOT_FOUND")

    # 4. Gemini rate limit (429) followed by successful Groq fallback
    lc.clear_llm_diagnostics()
    def mock_429_then_groq(provider, model, prompt_text, api_key, timeout_sec=15.0):
        if provider == "gemini":
            raise _http_err(429, "rate limit", headers={"Retry-After": "0"})
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": "gsk_FAKE", "TFE_LLM_CACHE": "0"}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_429_then_groq), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r4 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=1)
    rec("04_gemini_429_groq_fallback", r4["ok"] and r4["provider"] == "groq", str(r4.get("provider")))

    # 5. Provider timeout
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=socket.timeout("timed out")), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r5 = lc.call_llm_structured("test", max_retries_per_model=1)
    rec("05_provider_timeout", (not r5["ok"]) and r5["error_category"] == "REQUEST_TIMEOUT")

    # 6. HTTP 5xx followed by successful retry
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    seq_6 = [_http_err(503, "unavailable"), (200, valid_eval_json, None)]
    def mock_5xx(provider, model, prompt_text, api_key, timeout_sec=15.0):
        item = seq_6.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_5xx), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r6 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=2)
    rec("06_http_5xx_retry_success", r6["ok"] and r6["provider"] == "gemini" and len(r6["diagnostics"]) == 2)

    # 7. Empty LLM response
    ok7, _, err7 = lc.validate_editorial_eval_response("   ")
    rec("07_empty_llm_response", (not ok7) and err7 == "EMPTY_RESPONSE")

    # 8. Malformed JSON
    ok8, _, err8 = lc.validate_editorial_eval_response("not json at all {broken")
    rec("08_malformed_json", (not ok8) and err8 == "INVALID_JSON")

    # 9. Invalid evaluation schema (out-of-range score / missing fields)
    bad_schema = json.dumps({"hook_engagement_0_5": 9, "editorial_originality_0_5": 4, "storytelling_0_5": 4, "factual_consistency_0_5": 4, "weaknesses": [], "supporting_reasoning": "ok", "evaluation_status": "EVALUATED"})
    ok9, _, err9 = lc.validate_editorial_eval_response(bad_schema)
    rec("09_invalid_evaluation_schema", (not ok9) and err9 == "INVALID_SCHEMA")

    # 10. Both providers unavailable -> NOT_EVALUATED
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": "gsk_FAKE", "TFE_LLM_CACHE": "0"}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(500, "down")), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r10 = qg.run_llm_editorial_review(base_spec)
    rec("10_both_providers_unavailable", r10["status"] == "NOT_EVALUATED" and r10["editorial_pts"] == 0 and r10["hook_pts"] == 0)

    # 11. Successful structured evaluation
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_invoke_provider_once", return_value=(200, valid_eval_json, None)):
        r11 = qg.run_llm_editorial_review(base_spec)
    rec("11_successful_structured_eval", r11["status"] == "EVALUATED" and r11["editorial_pts"] == 4 and r11["hook_pts"] == 4)

    # 12. Strict cloud dry-run mandatory evaluation blocking (even if score >= 85)
    with patch.dict(os.environ, {"GEMINI_API_KEY": "", "GROQ_API_KEY": ""}, clear=False):
        r12 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, run_acoustic=False, run_llm=True, require_mandatory_eval=True)
    rec("12_strict_dry_run_mandatory_blocking", (r12["mandatory_eval_complete"] is False) and (r12["passed"] is False))

    # 13. Secret redaction in diagnostic logs
    red = lc.redact_secrets("GET https://x?key=AIzaSyAbcdef123456789012345 Authorization: Bearer gsk_SecretToken1234567890")
    rec("13_secret_redaction", ("AIzaSyAbcdef" not in red) and ("gsk_SecretToken" not in red) and ("[REDACTED" in red), red)

    # 14. Unverified RSS fallback claim rejection (numerical/financial Google News redirect without corroboration)
    ev_rss = {"status": "PARTIALLY_SUPPORTED", "canonical_url": "", "original_url": "https://news.google.com/rss/articles/xyz", "publisher": "news.google.com", "sentences": ["69% of Indian travellers use AI to plan holidays."], "full_text": "69% of Indian travellers use AI to plan holidays.", "method": "rss_summary_only_google_redirect"}
    c14 = cb.verify_claim_against_evidence("69% of Indian travellers use AI to plan holidays.", ev_rss, high_impact=True)
    rec("14_unverified_rss_fallback_rejected", c14["status"] == "UNSUPPORTED" and c14["entailment"] == "RSS_SUMMARY_INSUFFICIENT", c14["status"])

    # 15. Gemini 404 -> Groq succeeds
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    def mock_gem404_groq_ok(provider, model, prompt_text, api_key, timeout_sec=10.0):
        if provider == "gemini":
            raise _http_err(404, '{"error":{"status":"NOT_FOUND","message":"model not found"}}')
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": "gsk_FAKEKEY1234567890"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["gemini-2.5-flash"] if p == "gemini" else ["llama-3.3-70b-versatile"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_gem404_groq_ok):
        r15 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response)
    rec("15_gemini_404_groq_succeeds", r15["ok"] and r15["provider"] == "groq")

    # 16. Gemini timeout -> Groq succeeds
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    def mock_gem_to_groq_ok(provider, model, prompt_text, api_key, timeout_sec=10.0):
        if provider == "gemini":
            raise socket.timeout("timed out")
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": "gsk_FAKEKEY1234567890"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["gemini-flash-latest"] if p == "gemini" else ["llama-3.3-70b-versatile"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_gem_to_groq_ok), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r16 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=1)
    rec("16_gemini_timeout_groq_succeeds", r16["ok"] and r16["provider"] == "groq")

    # 17. Gemini 401 auth fail -> immediate Groq fallback
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    def mock_gem401_groq_ok(provider, model, prompt_text, api_key, timeout_sec=10.0):
        if provider == "gemini":
            raise _http_err(401, '{"error":{"message":"API key invalid"}}')
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": "gsk_FAKEKEY1234567890"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["gemini-2.5-flash", "gemini-flash-latest"] if p == "gemini" else ["llama-3.3-70b-versatile"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_gem401_groq_ok):
        r17 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response)
    gem_calls_17 = [d for d in r17["diagnostics"] if d["provider"] == "gemini"]
    rec("17_gemini_auth_fail_groq_succeeds", r17["ok"] and r17["provider"] == "groq" and len(gem_calls_17) == 1)

    # 18. Gemini cannot consume Groq reserved budget
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    import time as _t
    def mock_slow_gem_fast_groq(provider, model, prompt_text, api_key, timeout_sec=10.0):
        if provider == "gemini":
            _t.sleep(0.25)
            raise socket.timeout("slow")
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": "gsk_FAKEKEY1234567890"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["m1", "m2"] if p == "gemini" else ["llama-3.3-70b-versatile"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_slow_gem_fast_groq):
        r18 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response, max_budget_sec=5.0, provider_budgets={"gemini": 0.2, "groq": 4.0}, max_retries_per_model=2)
    rec("18_gemini_cannot_starve_groq", r18["ok"] and r18["provider"] == "groq")

    # 19. Actual provider transition logged only on transition
    fb_entries = [d["fallback_transition"] for d in r18["diagnostics"] if d["provider"] == "gemini"]
    rec("19_actual_provider_transition_logged", fb_entries[-1] == "fallback_to_groq" and any(d["provider"] == "groq" for d in r18["diagnostics"]))

    # 20. TTS models excluded
    rec("20_tts_models_excluded", not lc._is_gemini_text_model_eligible("gemini-2.5-flash-preview-tts", ["generateContent"]))

    # 21. Embedding models excluded
    rec("21_embedding_models_excluded", not lc._is_gemini_text_model_eligible("gemini-embedding-001", ["embedContent"]) and not lc._is_gemini_text_model_eligible("text-embedding-004", ["generateContent"]))

    # 22. Discovered but incompatible model rejected (400 INCOMPATIBLE_MODEL)
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_select_models_for_provider", return_value=["bad-model"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(400, '{"error":{"message":"Model does not support JSON mode"}}')):
        r22 = lc.call_llm_structured("test")
    rec("22_incompatible_model_rejected", (not r22["ok"]) and r22["error_category"] == "INCOMPATIBLE_MODEL")

    # 23. Global deadline enforced
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": "gsk_FAKEKEY1234567890"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", return_value=["m1"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=lambda *a, **kw: (_t.sleep(0.25), (_ for _ in ()).throw(socket.timeout("t")))):
        r23 = lc.call_llm_structured("test", max_budget_sec=0.2, provider_budgets={"gemini": 10.0, "groq": 10.0})
    rec("23_global_deadline_enforced", (not r23["ok"]) and r23["error_category"] == "REQUEST_TIMEOUT")

    # 24. Request timeout respects remaining budget
    observed_timeouts = []
    def mock_cap_timeout(provider, model, prompt_text, api_key, timeout_sec=10.0):
        observed_timeouts.append(timeout_sec)
        return 200, valid_eval_json, None
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_select_models_for_provider", return_value=["gemini-2.5-flash"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_cap_timeout):
        lc.call_llm_structured("test", timeout_sec=30.0, max_budget_sec=4.0, provider_budgets={"gemini": 2.0, "groq": 2.0})
    rec("24_request_timeout_respects_budget", bool(observed_timeouts) and observed_timeouts[0] <= 2.0, str(observed_timeouts))

    # 25. Both providers fail -> preflight fails closed
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": "gsk_FAKEKEY1234567890"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", return_value=["m1"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(503, "down")), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        pf25 = lc.run_llm_preflight()
    rec("25_both_providers_fail_preflight_closed", pf25["available"] is False)

    # 26. HTTP 400 errors accurately classified (not blindly MODEL_NOT_FOUND)
    c_auth = lc._classify_http_error(400, '{"error":{"message":"API_KEY_INVALID"}}')
    c_inc = lc._classify_http_error(400, '{"error":{"message":"Audio output modalities unsupported"}}')
    c_blk = lc._classify_http_error(400, '{"error":{"message":"Blocked by safety filter"}}')
    c_bad = lc._classify_http_error(400, '{"error":{"message":"Malformed request payload"}}')
    rec("26_http_400_accurate_classification", c_auth == "AUTHENTICATION_FAILED" and c_inc == "INCOMPATIBLE_MODEL" and c_blk == "CONTENT_BLOCKED" and c_bad == "BAD_REQUEST")

    # 27. Valid structured JSON response accepted and cached
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKEKEY1234567890", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_select_models_for_provider", return_value=["gemini-2.5-flash"]), \
         patch.object(lc, "_invoke_provider_once", return_value=(200, valid_eval_json, None)):
        r27 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response)
    rec("27_valid_structured_json_accepted", r27["ok"] and lc._MODEL_CACHE.get("gemini") == "gemini-2.5-flash")

    # 28. API credentials never appear in diagnostic logs
    diag_dump = json.dumps(lc.get_llm_diagnostics())
    rec("28_no_credentials_in_diagnostics", ("AIzaFAKEKEY" not in diag_dump) and ("gsk_FAKEKEY" not in diag_dump))

    # 29. Incomplete sentence repair before rendering (e.g. dangling 'for')
    s_rep = copy.deepcopy(base_spec)
    s_rep["phrases"] = [
        {"en": "Opposition targets government over the winter session's length.", "hi": "test।", "en_segments": ["Opposition targets government"]},
        {"en": "Parliament winter session begins on December 21.", "hi": "test।", "en_segments": ["Parliament winter session begins"]},
        {"en": "Opposition targets government over the winter session's length. Govt plans bigger LS, but allows just 10 days for", "hi": "test।", "en_segments": ["just 10 days for"]},
    ]
    did_rep = cb.validate_and_repair_episode_spec(s_rep)
    rec("29_prerender_incomplete_sentence_repaired", did_rep and (not qg.is_incomplete_sentence(s_rep["phrases"][2]["en"])[0]), s_rep["phrases"][2]["en"])

    # 30. Valid caption fragments not misclassified as incomplete sentences
    full_sent = "The Air Chief emphasized defense self-reliance for national security."
    segs = cb.make_caption_chunks(full_sent, 3, 6)
    rec("30_valid_caption_fragments_accepted", (not qg.is_incomplete_sentence(full_sent)[0]) and len(segs) >= 2)

    # 31. Post-gate content repair produces genuinely different content hash
    s_post = copy.deepcopy(base_spec)
    s_post["phrases"] = [
        {"en": "Opposition targets government over the winter session's length.", "hi": "test।", "en_segments": ["a"]},
        {"en": "Parliament winter session begins on December 21.", "hi": "test।", "en_segments": ["b"]},
        {"en": "Govt plans bigger LS, but allows just 10 days for", "hi": "test।", "en_segments": ["c"]},
    ]
    h_before = cb.spec_content_hash(s_post)
    cb.validate_and_repair_episode_spec(s_post, report={"critical_failures": ['Broken/incomplete sentences: ["phrase[2].en: dangling trailing word \'for\'"]']})
    h_after = cb.spec_content_hash(s_post)
    rec("31_post_gate_repair_changes_hash", (h_before != h_after) and (not qg.is_incomplete_sentence(s_post["phrases"][2]["en"])[0]))

    # 32. Identical failed content guard exists in orchestrator
    with open(os.path.join(BASE_DIR, "daily_orchestrator.py"), "r", encoding="utf-8") as f:
        orch_src = f.read()
    rec("32_identical_retry_abort_guard", "ABORT_IDENTICAL_RETRY" in orch_src and "spec_content_hash" in orch_src)

    # 33-36. Business category planning, alternative search, 4-category strict acceptance, safe failure
    rec("33_missing_business_category_detected", "FAILED_NO_VERIFIED_STORIES" in orch_src and "CATEGORY_PLANNING_REPORT.json" in orch_src)
    rec("34_alternative_business_feeds_configured", "INDIA_BIZ_ALT_FEEDS" in orch_src and "alternative_search" in orch_src)
    rec("35_four_category_strict_acceptance", "len(jobs) < 4" in orch_src and "all_four_planned" in orch_src)
    empty_stats = {}
    with patch.object(cb, "fetch_rss_items", return_value=[]):
        none_stories = cb.select_focused_stories([("BIZ & TECH", "https://example.com/rss")], "BIZ & TECH", set(), [], count=2, planning_stats=empty_stats)
    rec("36_safe_failure_when_no_verified_stories", none_stories == [] and empty_stats.get("verified_count") == 0)

    # 37. Groq-to-Gemini fallback
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    def mock_groq_fail_gem_ok(provider, model, prompt_text, api_key, timeout_sec=10.0):
        if provider == "groq":
            raise _http_err(503, "groq down")
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "groq", "GROQ_API_KEY": "gsk_FAKE", "GEMINI_API_KEY": "AIzaFAKE"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["openai/gpt-oss-120b"] if p == "groq" else ["gemini-flash-lite-latest"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_groq_fail_gem_ok), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r37 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=1)
    rec("37_groq_to_gemini_fallback", r37["ok"] and r37["provider"] == "gemini" and r37["model"] == "gemini-flash-lite-latest")

    # 38. Rate-limit cooldown skips rate-limited provider on next call
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    def mock_groq_429_gem_ok(provider, model, prompt_text, api_key, timeout_sec=10.0):
        if provider == "groq":
            raise _http_err(429, "rate limit", headers={"Retry-After": "10"})
        return 200, valid_eval_json, None
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "groq", "GROQ_API_KEY": "gsk_FAKE", "GEMINI_API_KEY": "AIzaFAKE"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["openai/gpt-oss-120b"] if p == "groq" else ["gemini-flash-lite-latest"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_groq_429_gem_ok), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        lc.call_llm_structured("test1", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=1)
        r38 = lc.call_llm_structured("test2", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=1)
    groq_cd_diags = [d for d in r38["diagnostics"] if d["provider"] == "groq" and d["retry_decision"] == "cooldown_active"]
    rec("38_rate_limit_cooldown_enforced", r38["ok"] and r38["provider"] == "gemini" and len(groq_cd_diags) == 1)

    # 39. Permanent model failure caching (404 not re-attempted)
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "gemini", "GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_discover_gemini_models", return_value=[]), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(404, "not found")):
        lc.call_llm_structured("test", max_retries_per_model=1)
    cached_selected = lc._select_models_for_provider("gemini", "AIzaFAKE", 10.0)
    rec("39_permanent_model_failure_cached", ("gemini", "gemini-flash-lite-latest") in lc._DEAD_MODELS and "gemini-flash-lite-latest" not in cached_selected)

    passed_n = sum(1 for r in results if r["ok"])
    out = {"total": len(results), "passed": passed_n, "failed": len(results) - passed_n, "results": results}
    with open(os.path.join(BASE_DIR, "LLM_FALLBACK_TEST_RESULTS.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"LLM_FALLBACK_TESTS: {passed_n}/{len(results)} passed.")


if __name__ == "__main__":
    run_llm_fallback_suite()
