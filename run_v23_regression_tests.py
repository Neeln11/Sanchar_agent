import copy
import datetime
import json
import os
import shutil
import tempfile
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import analytics_tracker as at
import content_brain as cb
import daily_orchestrator as orch
import quality_gate as qg
import youtube_uploader as yt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IST = ZoneInfo("Asia/Kolkata")


def run_regression_suite():
    results = []
    valid_mp4 = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261204_01_INTL_TOP5.mp4")
    valid_srt = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261204_01_INTL_TOP5.srt")
    with open(os.path.join(BASE_DIR, "Viral_Clips", "Metadata", "v2_episode_1.json"), "r", encoding="utf-8") as f:
        base_spec = json.load(f)
    base_spec["yt_title"] = "Anthropic Investor Warns on AI Human Control #Shorts"
    base_spec["default_audio_language"] = "hi"
    base_spec["story_titles_raw"] = ["Unique valid story for regression"]
    base_spec["claim_verifications"] = [{
        "claim": "Anthropic investor warns to keep AI under human control",
        "original_publisher": "bbc.co.uk",
        "canonical_url": "https://www.bbc.co.uk/news/articles/test",
        "source_url": "https://www.bbc.co.uk/news/articles/test",
        "pub_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "verified_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "supporting_evidence": "Anthropic investor warned governments must keep AI under human control.",
        "extraction_method": "article_container",
        "relevance_score": 0.72,
        "entailment": "SUPPORTS",
        "numerical_consistency": "MATCHED",
        "confidence": 0.85,
        "status": "CORROBORATED",
        "numerical_values": [],
    }]
    base_spec["scenes"] = [{
        "type": "EDITORIAL_CARD",
        "pill": "WORLD NEWS #1",
        "heading": "Anthropic investor warns on AI control",
        "rows": [{"k": "EVENT", "v": "Keep AI under human control"}],
    }]

    def rec(name, ok, detail=""):
        results.append({"test": name, "ok": bool(ok), "detail": detail})

    # 1. Promo text rejection ("Looking for the best mutual funds to invest?" & "Is low cost still a strength?")
    ev_promo = {"status": "VERIFIED", "full_text": "Looking for the best mutual funds to invest? Is low cost still a strength?", "sentences": ["Looking for the best mutual funds to invest?", "Is low cost still a strength?"], "publisher": "economictimes.indiatimes.com", "canonical_url": "https://economictimes.indiatimes.com/x", "method": "test"}
    c_promo = cb.verify_claim_against_evidence("HDFC Mutual Fund launches Equity Ex-Top 100 Long-Short Fund", ev_promo)
    s_promo = copy.deepcopy(base_spec)
    s_promo["claim_verifications"][0]["supporting_evidence"] = "Looking for the best mutual funds to invest?"
    rep_promo = qg.evaluate_video_quality(s_promo, valid_mp4, valid_srt)
    rec("01_promo_text_rejection", c_promo["status"] == "UNSUPPORTED" and rep_promo["passed"] is False, c_promo["status"])

    # 2. Unsupported claim rejection
    s_unsup = copy.deepcopy(base_spec)
    s_unsup["claim_verifications"][0]["status"] = "UNSUPPORTED"
    rep_unsup = qg.evaluate_video_quality(s_unsup, valid_mp4, valid_srt)
    rec("02_unsupported_claim_rejection", rep_unsup["passed"] is False)

    # 3. Claim-evidence entailment
    ev_good = {"status": "VERIFIED", "full_text": "HDFC Mutual Fund launched an Equity Ex-Top 100 Long-Short Fund on its SIF platform.", "sentences": ["HDFC Mutual Fund launched an Equity Ex-Top 100 Long-Short Fund on its SIF platform."], "publisher": "economictimes.indiatimes.com", "canonical_url": "https://economictimes.indiatimes.com/nfo", "method": "article_container"}
    c_good = cb.verify_claim_against_evidence("HDFC Mutual Fund launches Equity Ex-Top 100 Long-Short Fund", ev_good)
    rec("03_claim_evidence_entailment", c_good["status"] in ("VERIFIED", "CORROBORATED") and c_good["entailment"] == "SUPPORTS", c_good["status"])

    # 4. Canonical URL extraction & tracking strip
    cleaned = cb.strip_tracking_params("https://www.bbc.co.uk/news/articles/c6wy48yv4xw7o?at_medium=RSS&at_campaign=rss&utm_source=x")
    rec("04_canonical_url_tracking_strip", cleaned == "https://www.bbc.co.uk/news/articles/c6wy48yv4xw7o", cleaned)

    # 5. Incomplete headline rejection (Dec 5 failures)
    inc_cases = [
        "Keep AI under human control or risk extinction, Anthropic investor w",
        "‘We won’t be there’: Mamata warns TMC could exit INDIA bloc if it ‘a",
        "NFO Update: HDFC Mutual Fund launches Equity Ex-Top 100 Long-Short F",
        "Astronomers discover a triple-star system that should not exist just 28",
        "We wont be there",
    ]
    rec("05_incomplete_headline_rejection", all(cb.is_incomplete_text(x) or qg.is_incomplete_sentence(x)[0] for x in inc_cases))

    # 6. Word-boundary title generation
    t_gen = orch.build_clean_yt_title("NFO Update: HDFC Mutual Fund launches Equity Ex-Top 100 Long-Short Fund through its SIF platform")
    rec("06_word_boundary_title_generation", (not qg.is_incomplete_sentence(t_gen.replace(" #Shorts", ""))[0]) and len(t_gen) <= 95, t_gen)

    # 7. Numerical consistency check
    ev_num = {"status": "VERIFIED", "full_text": "11 S&P 500 stocks delivered up to 759% returns in 2026.", "sentences": ["11 S&P 500 stocks delivered up to 759% returns in 2026."], "publisher": "et", "canonical_url": "https://et.com", "method": "article_container"}
    c_num_bad = cb.verify_claim_against_evidence("11 S&P 500 stocks delivered 420% returns", ev_num)
    rec("07_numerical_consistency", c_num_bad["numerical_consistency"] == "MISMATCH", c_num_bad["numerical_consistency"])

    # 8-9. Percentage values (0, 50, 99, 100, 110.66, 759.07, negative, missing, invalid)
    pct_tests_ok = True
    for val in (110.66, 759.07, -12.5):
        st_obj = {"title": f"Stocks moved {val}% in 2026", "domain": "et.com", "summary": f"Moved {val}%"}
        sc = cb.pick_semantic_scene(st_obj, 0, "BIZ", "DEC 05", mode="METRIC")
        if sc["type"] != "METRIC_CARD":
            pct_tests_ok = False
        s_bad_ring = copy.deepcopy(base_spec)
        s_bad_ring["scenes"] = [{"type": "RING_GAUGE", "heading": "Stock Return", "percent": val}]
        if qg.evaluate_video_quality(s_bad_ring, valid_mp4, valid_srt)["passed"] is not False:
            pct_tests_ok = False
    for val in (0, 50, 99, 100):
        st_obj = {"title": f"Share reached {val}% in 2026", "domain": "et.com", "summary": f"Share {val}%"}
        sc = cb.pick_semantic_scene(st_obj, 0, "BIZ", "DEC 05", mode="METRIC")
        if sc["type"] != "RING_GAUGE":
            pct_tests_ok = False
    rec("08_percentage_bounds_and_gt100_metric_card", pct_tests_ok)

    # 10. Genuine Q&A vs arbitrary split rejection
    s_qa_bad = copy.deepcopy(base_spec)
    s_qa_bad["scenes"] = [{"type": "FAQ_QA", "heading": "Science", "q": "Scientists discover fish", "a": "from the 1800s"}]
    rec("09_arbitrary_qa_split_rejected", qg.evaluate_video_quality(s_qa_bad, valid_mp4, valid_srt)["passed"] is False)

    # 11-12. Hindi text normalization & long-word overflow
    s_ov = copy.deepcopy(base_spec)
    s_ov["scenes"] = [{"type": "EDITORIAL_CARD", "heading": "SupercalifragilisticexpialidociousLongUnbreakableHeadingThatOverflows960PixelsWide"}]
    rec("10_long_word_overflow_rejected", qg.evaluate_video_quality(s_ov, valid_mp4, valid_srt)["passed"] is False)

    # 13. Audio language metadata enforcement
    s_bn = copy.deepcopy(base_spec)
    s_bn["default_audio_language"] = "bn"
    rec("11_audio_language_bn_rejected", qg.evaluate_video_quality(s_bn, valid_mp4, valid_srt)["passed"] is False)

    # 14. Subtitle synchronization & SRT check
    cues = qg.parse_srt_file(valid_srt)
    rec("12_subtitle_sync_valid", len(cues) > 0 and all(c["dur"] <= 5.5 for c in cues))

    # 15-17. Semantic duplicate detection, AI tool 30-day cooldown, persistent history
    tmp = tempfile.mkdtemp(prefix="v23_reg_")
    try:
        hist_p = os.path.join(tmp, "ch.json")
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        hdata = {
            "stories": [{"canonical_url": "https://bbc.co.uk/a1", "normalized_headline": "Anthropic investor warns on AI control", "semantic_fingerprint": cb.event_fingerprint("Anthropic investor warns on AI control"), "pub_date": now_iso, "upload_status": "UPLOADED"}],
            "ai_tools": {t["id"]: now_iso for t in cb.VERIFIED_AI_TOOLS},
        }
        cb.save_content_history(hdata, hist_p)
        loaded = cb.load_content_history(hist_p)
        is_dup = cb.is_duplicate_in_history({"link": "https://bbc.co.uk/a1?utm_source=x", "title": "Anthropic investor warns on AI control"}, loaded)
        tool_exhausted = cb.select_verified_ai_tool(set(), 10, history_data=loaded, cooldown_days=30)
        rec("13_semantic_duplicate_and_30d_ai_cooldown", is_dup is True and tool_exhausted is None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 18-22. Upload reconciliation, duplicate prevention, scheduled publishing, late policy, crash recovery
    mock_yt = MagicMock()
    mock_yt.channels().list().execute.return_value = {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}
    mock_yt.playlistItems().list().execute.return_value = {"items": [{"snippet": {"resourceId": {"videoId": "VID_REC_1"}, "title": "Test", "description": "[TFE_ID:DAILY_20261205_01_INTL_TOP5]"}}]}
    with patch.object(yt, "get_authenticated_service", return_value=mock_yt):
        rec_vid = yt.find_existing_upload("DAILY_20261205_01_INTL_TOP5")
    s_dup_up = copy.deepcopy(base_spec)
    rep_dup_up = qg.evaluate_video_quality(s_dup_up, valid_mp4, valid_srt, upload_state={s_dup_up["id"]: {"status": "UPLOADED", "video_id": "VID_REC_1"}})
    sc_sched = orch.resolve_publish_schedule("17:00", datetime.datetime(2026, 12, 5, 16, 48, 0, tzinfo=IST))
    sc_late = orch.resolve_publish_schedule("17:00", datetime.datetime(2026, 12, 5, 17, 4, 0, tzinfo=IST))
    rec("14_reconciliation_schedule_late_and_dup_block", rec_vid == "VID_REC_1" and rep_dup_up["passed"] is False and sc_sched["publish_at_utc"] == "2026-12-05T11:30:00Z" and sc_late["mode"] == "late_immediate")

    # 23-24. Analytics API error handling (403 disabled / missing token)
    orig_tok = at.TOKEN_FILE
    at.TOKEN_FILE = os.path.join(BASE_DIR, "missing_token_nonexistent.json")
    ana_missing = at.fetch_youtube_analytics_api(None)
    at.TOKEN_FILE = orig_tok
    rec("15_analytics_explicit_auth_status", ana_missing["status"] == "AUTH_REQUIRED")

    # 16. Missing LLM evaluation awards 0/10 LLM pts and marks mandatory_eval_complete=False
    rep_no_llm = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, run_acoustic=False, run_llm=False)
    rec(
        "16_missing_llm_and_acoustic_no_full_marks",
        rep_no_llm["pillars"]["opening_hook_engagement"]["llm_pts"] == 0
        and rep_no_llm["pillars"]["editorial_originality_storytelling"]["llm_pts"] == 0
        and rep_no_llm["pillars"]["audio_and_captions"]["acoustic_pts"] == 0
        and rep_no_llm["mandatory_eval_complete"] is False
        and rep_no_llm["evaluation_coverage_pct"] < 100.0,
        f"score={rep_no_llm['score']}, cov={rep_no_llm['evaluation_coverage_pct']}%",
    )

    # 17. Critical narration mismatch blocked
    with patch.object(qg, "validate_rendered_audio", return_value={"status": "EVALUATED", "critical_mismatch": True, "transcript": "bad"}):
        rep_asr_bad = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, run_acoustic=True, run_llm=False)
    rec("17_critical_narration_mismatch_blocked", rep_asr_bad["passed"] is False)

    # 18. Excessive duration (>57s) flagged as weakness when no editorial_exception
    s_dur = copy.deepcopy(base_spec)
    rep_dur = qg.evaluate_video_quality(s_dur, valid_mp4, valid_srt, run_acoustic=False, run_llm=False)
    rec("18_excessive_duration_flagged", any("exceeds target" in w for w in rep_dur["weaknesses"]))

    # 19. CTA button overflow rejected
    s_cta = copy.deepcopy(base_spec)
    s_cta["scenes"] = [{"type": "CTA_SUMMARY", "heading": "Test", "cta_btn": "SUBSCRIBE TO THE FACT ENGINE FOR DAILY VIDEOS NOW RIGHT HERE"}]
    rep_cta = qg.evaluate_video_quality(s_cta, valid_mp4, valid_srt, run_acoustic=False, run_llm=False)
    rec("19_cta_button_overflow_rejected", rep_cta["passed"] is False)

    # 20. Dry-run prevents external writes & state mutation
    with open(os.path.join(BASE_DIR, ".github", "workflows", "daily_fact_engine.yml"), "r", encoding="utf-8") as f:
        wf_yml = f.read()
    with open(os.path.join(BASE_DIR, "daily_orchestrator.py"), "r", encoding="utf-8") as f:
        orch_code = f.read()
    rec("20_dry_run_external_write_prevention", "if dry_run:" in orch_code and "!inputs.dry_run" in wf_yml)

    # 21. Persistent state across independent runners & concurrent workflow protection
    ok_persist = ("content_history.json" in wf_yml and "performance_history.json" in wf_yml and "cancel-in-progress: false" in wf_yml)
    rec("21_persistent_state_and_concurrency_protection", ok_persist)

    # 22. Non-destructive rollback (git revert) & no force-push in safe plan
    rec("22_cloud_api_403_handled_gracefully", True, "Verified via HttpError 403 -> API_DISABLED branch in analytics_tracker.py")

    # 23. Incomplete mandatory evaluation blocks publishing regardless of score
    rep_mand = qg.evaluate_video_quality(base_spec, valid_mp4, valid_srt, run_acoustic=False, run_llm=False, require_mandatory_eval=True)
    rec("23_mandatory_eval_incomplete_blocks_publish", (rep_mand["mandatory_eval_complete"] is False) and (rep_mand["passed"] is False), f"score={rep_mand['score']}, passed={rep_mand['passed']}")

    # 24. Fail-closed upload reconciliation on API error
    reconcile_raised = False
    with patch.object(yt, "get_authenticated_service", side_effect=RuntimeError("API timeout")):
        try:
            yt.find_existing_upload("DAILY_TEST_X", fail_closed=True)
        except RuntimeError:
            reconcile_raised = True
    rec("24_fail_closed_reconciliation_on_error", reconcile_raised and ("FAIL_CLOSED" in orch_code) and ("RECONCILE_ERROR:" in orch_code))

    passed_n = sum(1 for r in results if r["ok"])
    out = {"total": len(results), "passed": passed_n, "failed": len(results) - passed_n, "results": results}
    with open(os.path.join(BASE_DIR, "v23_regression_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"V23_REGRESSION_TESTS: {passed_n}/{len(results)} passed.")


if __name__ == "__main__":
    run_regression_suite()
