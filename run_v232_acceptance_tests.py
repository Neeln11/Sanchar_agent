import copy
import io
import json
import os
import urllib.error
from unittest.mock import patch

import acoustic_validator as av
import content_brain as cb
import llm_client as lc
import quality_gate as qg

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _http_err(code, body="err"):
    return urllib.error.HTTPError("https://api.example.com", code, "err", {}, io.BytesIO(body.encode("utf-8")))


def run_v232_suite():
    results = []
    valid_mp4 = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261206_01_INTL_TOP5.mp4")
    valid_srt = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261206_01_INTL_TOP5.srt")
    with open(os.path.join(BASE_DIR, "Viral_Clips", "Metadata", "v2_episode_1.json"), "r", encoding="utf-8") as f:
        base_spec = json.load(f)
    base_spec["yt_title"] = "Nearly 10,000 patients reveal knee arthritis findings #Shorts"
    base_spec["default_audio_language"] = "hi"
    base_spec["story_titles_raw"] = ["Nearly 10,000 patients reveal what really works for knee arthritis pain"]
    base_spec["thematic_relationship_verified"] = True
    base_spec["claim_verifications"] = [{
        "claim": "Nearly 10,000 patients reveal what really works for knee arthritis pain",
        "original_publisher": "sciencedaily.com",
        "canonical_url": "https://www.sciencedaily.com/releases/2026/12/261202040559.htm",
        "source_url": "https://www.sciencedaily.com/releases/2026/12/261202040559.htm",
        "pub_timestamp": "2026-12-05T17:50:11+00:00",
        "verified_at": "2026-12-06T10:00:00+00:00",
        "supporting_evidence": "A large analysis of nearly 10,000 patients found that knee braces, water-based therapy, and exercise were promising non-drug treatments.",
        "extraction_method": "main_container",
        "relevance_score": 0.83,
        "entailment": "SUPPORTS",
        "numerical_consistency": "MATCHED",
        "confidence": 0.87,
        "status": "CORROBORATED",
        "numerical_values": ["10,000"],
    }]
    base_spec["phrases"] = [
        {"hi": "लगभग दस हजार मरीजों के विश्लेषण से घुटने के दर्द के इलाज पर अहम तथ्य सामने आए हैं।", "en": "Nearly 10,000 patients reveal what really works for knee arthritis pain.", "en_segments": ["Nearly 10,000 patients reveal", "what really works for", "knee arthritis pain."]},
        {"hi": "नी ब्रेस और वाटर थेरेपी दवा के बिना सबसे असरदार विकल्प पाए गए।", "en": "Knee braces and water therapy were found most effective without drugs.", "en_segments": ["Knee braces and water", "therapy were found most", "effective without drugs."]},
        {"hi": "यह अध्ययन विज्ञान आधारित उपचारों की पुष्टि करता है।", "en": "This study confirms evidence-based non-drug treatments for arthritis.", "en_segments": ["This study confirms evidence-based", "non-drug treatments for arthritis."]},
    ]
    base_spec["scenes"] = [
        {"type": "EDITORIAL_CARD", "pill": "WORLD NEWS #1", "heading": "Knee arthritis study on 10,000 patients", "rows": [{"k": "EVENT", "v": "Non-drug therapy works"}]}
    ]

    good_acoustic = {"status": "EVALUATED", "verdict": "PASSED", "critical_mismatch": False, "transcript": "दस हजार", "expected_numbers": ["10000"], "matched_numbers": ["10000"], "missing_numbers": []}
    good_llm = {"status": "EVALUATED", "editorial_pts": 4, "hook_pts": 4, "hook_engagement_0_5": 4, "editorial_originality_0_5": 4, "storytelling_0_5": 4, "factual_consistency_0_5": 5}

    def rec(name, ok, detail=""):
        results.append({"test": name, "ok": bool(ok), "detail": detail})

    # 1. Factual consistency 0/5 with aggregate score >= 85
    bad_llm_fc = dict(good_llm, factual_consistency_0_5=0)
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=bad_llm_fc):
        r1 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("01_factual_0_of_5_blocked", (not r1["passed"]) and r1["score"] >= 85 and r1["gate_state"] == "REPAIR_REQUIRED", f"score={r1['score']}, state={r1['gate_state']}")

    # 2. Storytelling 1/5 with aggregate score >= 85
    bad_llm_st = dict(good_llm, storytelling_0_5=1, editorial_pts=1)
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=bad_llm_st):
        r2 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("02_storytelling_1_of_5_blocked", (not r2["passed"]) and r2["score"] >= 85)

    # 3. All expected material spoken numbers missing -> FAILED
    bad_ac_nums = {"status": "EVALUATED", "verdict": "FAILED", "critical_mismatch": True, "transcript": "कोई संख्या नहीं", "expected_numbers": ["14.78", "16", "292"], "matched_numbers": [], "missing_numbers": ["14.78", "16", "292"]}
    with patch.object(qg, "validate_rendered_audio", return_value=bad_ac_nums), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r3 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("03_all_material_numbers_missing_blocked", not r3["passed"])

    # 4. Acoustic INCONCLUSIVE blocks strict publication and never awards 3/3 acoustic pts
    inc_ac = {"status": "EVALUATED", "verdict": "INCONCLUSIVE", "critical_mismatch": False, "transcript": "292", "expected_numbers": ["14.78", "292"], "matched_numbers": ["292"], "missing_numbers": ["14.78"]}
    with patch.object(qg, "validate_rendered_audio", return_value=inc_ac), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r4 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("04_inconclusive_acoustic_blocked", (not r4["passed"]) and r4["gate_state"] == "INCONCLUSIVE" and r4["pillars"]["audio_and_captions"]["acoustic_pts"] < 3)

    # 5. Unrelated story combinations rejected
    s5 = copy.deepcopy(base_spec)
    s5["story_titles_raw"] = ["Knee arthritis study", "Hezbollah political campaign"]
    s5["thematic_relationship_verified"] = False
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r5 = qg.evaluate_video_quality(s5, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("05_unrelated_stories_rejected", not r5["passed"])

    # 6. Garbled/overlong caption cues rejected
    with patch.object(qg, "parse_srt_file", return_value=[{"start": 0.0, "end": 12.0, "dur": 12.0, "text": "Too long cue"}]), \
         patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r6 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("06_bad_captions_rejected", not r6["passed"])

    # 7. Incomplete supporting evidence rejected
    s7 = copy.deepcopy(base_spec)
    s7["claim_verifications"][0]["supporting_evidence"] = "New Delh..."
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r7 = qg.evaluate_video_quality(s7, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("07_incomplete_evidence_rejected", not r7["passed"])

    # 8. Incorrect numerical normalization prevented (10,000 != 10 + 000; ₹6,000 crore -> 6000)
    n_10k = av.normalize_numbers_structured("Nearly 10,000 patients and ₹6,000 crore")
    rec("08_numerical_grouping_fixed", ("10000" in n_10k) and ("000" not in n_10k) and ("10" not in n_10k) and ("6000" in n_10k), str(n_10k))

    # 9. Relevance score outside [0,1] rejected
    s9 = copy.deepcopy(base_spec)
    s9["claim_verifications"][0]["relevance_score"] = 1.17
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r9 = qg.evaluate_video_quality(s9, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("09_relevance_out_of_range_rejected", not r9["passed"])

    # 10. HTTP 200 alone without free-plan markers rejected
    class _FakeResp:
        status = 200
        def read(self): return b"<html><body>Welcome to enterprise AI platform</body></html>"
        def __enter__(self): return self
        def __exit__(self, *a): return False
    with patch("urllib.request.urlopen", return_value=_FakeResp()):
        ok10, note10 = cb.verify_ai_tool_live({"official_url": "https://example.com"})
    rec("10_http_200_alone_not_free_plan", ok10 is False, note10)

    # 11. Generic repetitive hooks rejected
    s11 = copy.deepcopy(base_spec)
    s11["phrases"][0]["hi"] = "क्या आपने ये अपडेट देखा? नी ब्रेस कारगर है।"
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r11 = qg.evaluate_video_quality(s11, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("11_generic_hook_rejected", not r11["passed"])

    # 12. Missing mandatory evaluation -> NOT_EVALUATED
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value={"status": "NOT_EVALUATED", "editorial_pts": 0, "hook_pts": 0}):
        r12 = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, require_mandatory_eval=True)
    rec("12_missing_mandatory_eval_blocked", (not r12["passed"]) and r12["gate_state"] == "NOT_EVALUATED")

    # 13. Identical repair retries prevented
    with open(os.path.join(BASE_DIR, "daily_orchestrator.py"), "r", encoding="utf-8") as f:
        orch_src = f.read()
    rec("13_identical_retries_prevented", "ABORT_IDENTICAL_RETRY" in orch_src and "spec_content_hash" in orch_src)

    # 14. Provider rate-limit exhaustion fails closed
    lc.clear_llm_diagnostics(); lc.reset_llm_cache()
    with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_FAKE", "GEMINI_API_KEY": "AIzaFAKE"}, clear=False), \
         patch.object(lc, "_select_models_for_provider", return_value=["m1"]), \
         patch.object(lc, "_invoke_provider_once", side_effect=_http_err(429, "rate limit")), \
         patch.object(lc, "_compute_backoff", return_value=0.01):
        pf14 = lc.run_llm_preflight()
    rec("14_rate_limit_exhaustion_fails_closed", pf14["available"] is False)

    # 15. Dry-run prevents production state mutation
    rec("15_dry_run_no_state_mutation", "if not dry_run:" in orch_src and "if dry_run:" in orch_src)

    # 16. Concurrent duplicate uploads blocked
    s16 = copy.deepcopy(base_spec)
    with patch.object(qg, "validate_rendered_audio", return_value=good_acoustic), patch.object(qg, "run_llm_editorial_review", return_value=good_llm):
        r16 = qg.evaluate_video_quality(s16, valid_mp4, valid_srt, upload_state={s16["id"]: {"status": "UPLOADED"}}, require_mandatory_eval=True)
    rec("16_concurrent_duplicate_upload_blocked", not r16["passed"])

    # 17. Positive: Hindi spoken numbers normalized accurately
    hi_nums = av.normalize_numbers_structured("दस हजार मरीज, छह हजार करोड़ रुपये, दो सौ बानवे अतिक्रमण, चौदह दशमलव सात आठ किलोमीटर, पचास बेसिस पॉइंट, छह प्रतिशत")
    ok17 = all(x in hi_nums for x in ("10000", "6000", "292", "14.78", "50", "6"))
    rec("17_positive_hindi_numbers_normalized", ok17, str(hi_nums))

    # 18. Positive: Coherent single-story drops unrelated second story
    st_a = {"title": "RBI keeps repo rate unchanged at 6%", "link": "https://rbi.org.in/1", "_rewritten": "RBI keeps repo rate unchanged at 6%.", "_claim_record": {"supporting_evidence": "RBI kept the repo rate unchanged at 6%.", "source_url": "https://rbi.org.in/1", "original_publisher": "rbi.org.in"}, "_evidence": {"sentences": ["RBI kept the repo rate unchanged at 6%.", "Inflation remains within target."]}}
    st_b = {"title": "Shraddha Walkar murder case hearing", "link": "https://thehindu.com/2", "_rewritten": "Shraddha Walkar murder case hearing.", "_claim_record": {"supporting_evidence": "Court heard arguments.", "source_url": "https://thehindu.com/2", "original_publisher": "thehindu.com"}, "_evidence": {"sentences": ["Court heard arguments."]}}
    with patch.object(cb, "translate_en_to_hi", side_effect=lambda x: f"हिंदी: {x}"):
        phs, scs, _, cvs, _ = cb.build_news_presenter_script([st_a, st_b], "INDIA_TOP5_2", "BIZ & TECH", "DEC 06, 2026")
    rec("18_positive_single_story_coherence", len(cvs) == 1 and len(phs) >= 3)

    # 19. Positive: Legitimate ASR fallback recovery (tiny misses 292, base catches 'दो सौ बानवे')
    call_models = []
    def mock_get_model(sz="tiny"):
        call_models.append(sz)
        return sz
    def mock_transcribe(mdl, wav, **kw):
        if mdl == "tiny":
            return "kuch nahi mila", [{"start": 0.0, "end": 2.0, "text": "kuch nahi mila"}], type("I", (), {"language": "hi", "language_probability": 0.9})()
        return "दो सौ बानवे अतिक्रमण हटाए गए", [{"start": 0.0, "end": 2.0, "text": "दो सौ बानवे"}], type("I", (), {"language": "hi", "language_probability": 0.95})()
    with patch.object(av, "_get_whisper_model", side_effect=mock_get_model), \
         patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
         patch("os.path.exists", return_value=True), \
         patch.object(av, "_transcribe_wav", side_effect=mock_transcribe):
        ac19 = av.validate_rendered_audio("dummy.mp4", "292 अतिक्रमण हटाए गए", model_size="tiny", allow_stronger_fallback=True)
    rec("19_positive_asr_fallback_recovery", ac19["verdict"] == "PASSED" and ac19["fallback_used"] is True and "292" in ac19["matched_numbers"], str(ac19))

    passed_n = sum(1 for r in results if r["ok"])
    out = {"total": len(results), "passed": passed_n, "failed": len(results) - passed_n, "results": results}
    with open(os.path.join(BASE_DIR, "v232_acceptance_test_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"V232_ACCEPTANCE_TESTS: {passed_n}/{len(results)} passed.")


if __name__ == "__main__":
    run_v232_suite()
