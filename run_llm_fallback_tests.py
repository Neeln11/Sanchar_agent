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
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": "gsk_FAKE"}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=mock_429_then_groq), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r4 = lc.call_llm_structured("test", validator_fn=lc.validate_editorial_eval_response, max_retries_per_model=1)
    rec("04_gemini_429_groq_fallback", r4["ok"] and r4["provider"] == "groq", str(r4.get("provider")))

    # 5. Provider timeout
    lc.clear_llm_diagnostics()
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=socket.timeout("timed out")), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r5 = lc.call_llm_structured("test", max_retries_per_model=1)
    rec("05_provider_timeout", (not r5["ok"]) and r5["error_category"] == "REQUEST_TIMEOUT")

    # 6. HTTP 5xx followed by successful retry
    lc.clear_llm_diagnostics()
    seq_6 = [_http_err(503, "unavailable"), (200, valid_eval_json, None)]
    def mock_5xx(provider, model, prompt_text, api_key, timeout_sec=15.0):
        item = seq_6.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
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
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": "gsk_FAKE"}, clear=False), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(500, "down")), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        r10 = qg.run_llm_editorial_review(base_spec)
    rec("10_both_providers_unavailable", r10["status"] == "NOT_EVALUATED" and r10["editorial_pts"] == 0 and r10["hook_pts"] == 0)

    # 11. Successful structured evaluation
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaFAKE", "GROQ_API_KEY": ""}, clear=False), \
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

    passed_n = sum(1 for r in results if r["ok"])
    out = {"total": len(results), "passed": passed_n, "failed": len(results) - passed_n, "results": results}
    with open(os.path.join(BASE_DIR, "LLM_FALLBACK_TEST_RESULTS.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"LLM_FALLBACK_TESTS: {passed_n}/{len(results)} passed.")


if __name__ == "__main__":
    run_llm_fallback_suite()
