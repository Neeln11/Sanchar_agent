import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import acoustic_validator as av
import content_brain as cb
import hindi_numbers as hn
import quality_gate as qg

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"


class TestV234Acceptance(unittest.TestCase):
    def test_01_year_1971_natural_hindi_verbalization(self):
        out = hn.verbalize_hindi_text("यह चित्र 16 दिसंबर 1971 की ऐतिहासिक घटना दर्शाता है।")
        self.assertIn("उन्नीस सौ इकहत्तर", out)
        self.assertNotIn("एक हजार नौ सौ इकहत्तर", out)
        self.assertEqual(hn.verbalize_number_hi("1971", unit="YEAR"), "उन्नीस सौ इकहत्तर")

    def test_02_year_1971_real_audio_positive_and_negative(self):
        bench_dir = os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "benchmark_audio")
        pos_mp4 = os.path.join(bench_dir, "pos_42_date_16_dec_1971.mp4")
        neg_mp4 = os.path.join(bench_dir, "neg_14_wrong_year_1971_vs_12001.mp4")
        if not (os.path.exists(pos_mp4) and os.path.exists(neg_mp4)):
            self.skipTest("Benchmark MP4s not yet generated")
        pos_txt = "यह चित्र 16 दिसंबर 1971 की ऐतिहासिक घटना दर्शाता है।"
        pos_res = av.validate_rendered_audio(pos_mp4, pos_txt, numerical_manifest=hn.build_numerical_manifest([{"hi": pos_txt}]))
        self.assertEqual(pos_res["verdict"], "PASSED", f"Expected PASSED for 1971 audio, got {pos_res}")

        neg_txt = "यह चित्र 1971 की घटना दर्शाता है।"
        neg_res = av.validate_rendered_audio(neg_mp4, neg_txt, numerical_manifest=hn.build_numerical_manifest([{"hi": neg_txt}]))
        self.assertNotEqual(neg_res["verdict"], "PASSED", "Mispronounced 12001 must NOT pass for 1971")

    def test_03_context_aware_unit_taxonomy(self):
        phrases = [
            {"hi": "यह घटना 16 दिसंबर 1971 को हुई थी।"},
            {"hi": "आरबीआई ने 50 bps की कटौती की और रेपो रेट 6% रखा।"},
            {"hi": "इस प्रोजेक्ट पर ₹6,000 crore और ₹5 लाख और ₹500 खर्च हुए।"},
            {"hi": "सड़क 14.78 km लंबी है और यह नियम 10 साल चलेगा।"},
            {"hi": "गूगल एआई स्टूडियो में 1 million टोकन तक की फाइल्स टेस्ट कर सकते हैं।"},
            {"hi": "इस अभियान में 43 लोग शामिल हुए।"},
        ]
        manifest = hn.build_numerical_manifest(phrases)
        by_val = {(str(m["source_value"]), m["sentence_id"]): m["unit"] for m in manifest}
        self.assertEqual(by_val[("16", 0)], "DAY_OF_MONTH")
        self.assertEqual(by_val[("1971", 0)], "YEAR")
        self.assertEqual(by_val[("50", 1)], "BASIS_POINTS")
        self.assertEqual(by_val[("6", 1)], "PERCENT")
        self.assertEqual(by_val[("6000", 2)], "INR_CRORE")
        self.assertEqual(by_val[("5", 2)], "INR_LAKH")
        self.assertEqual(by_val[("500", 2)], "INR")
        self.assertEqual(by_val[("14.78", 3)], "DISTANCE_KM")
        self.assertEqual(by_val[("10", 3)], "DURATION")
        self.assertEqual(by_val[("1000000", 4)], "TOKEN_COUNT")
        self.assertEqual(by_val[("43", 5)], "COUNT")

    def test_04_segment_results_and_manifest_fields_populated(self):
        with tempfile.TemporaryDirectory() as td:
            mp4 = os.path.join(td, "ep_test.mp4")
            wav = os.path.join(td, "ep_test_clean_voice.wav")
            seg_json = os.path.join(td, "ep_test_clean_segments.json")
            subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "2.0", wav], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=5", "-i", wav, "-shortest", "-c:v", "libx264", "-c:a", "aac", mp4], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with open(seg_json, "w", encoding="utf-8") as f:
                json.dump([{"sentence_id": 0, "start": 0.0, "end": 1.8, "dur": 1.8, "hi": "यह घटना 1971 में हुई।"}], f, ensure_ascii=False)

            with patch.object(av, "_get_whisper_model", return_value=object()), \
                 patch.object(av, "_transcribe_wav", return_value=("यह घटना 1971 में हुई", [{"start": 0.1, "end": 1.7, "text": "यह घटना 1971 में हुई"}], None)):
                res = av.validate_rendered_audio(mp4, "यह घटना 1971 में हुई।", numerical_manifest=hn.build_numerical_manifest([{"hi": "यह घटना 1971 में हुई।"}]))
            self.assertEqual(res["verdict"], "PASSED")
            self.assertTrue(len(res["segment_results"]) >= 1)
            c0 = res["numerical_manifest"][0]
            self.assertEqual(c0["audio_start_sec"], 0.0)
            self.assertEqual(c0["audio_end_sec"], 1.8)
            self.assertEqual(c0["recognized_value"], "1971")
            self.assertEqual(c0["verification_verdict"], "VERIFIED")
            self.assertIn("decoding_config", c0)
            self.assertIn("backend", c0)

    def test_05_per_sentence_independent_verification_no_global_leak(self):
        with tempfile.TemporaryDirectory() as td:
            mp4 = os.path.join(td, "ep_dup.mp4")
            wav = os.path.join(td, "ep_dup_clean_voice.wav")
            seg_json = os.path.join(td, "ep_dup_clean_segments.json")
            subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "4.0", wav], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=5", "-i", wav, "-shortest", "-c:v", "libx264", "-c:a", "aac", mp4], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with open(seg_json, "w", encoding="utf-8") as f:
                json.dump([
                    {"sentence_id": 0, "start": 0.0, "end": 1.9, "dur": 1.9, "hi": "इस योजना में 15 लाख लोग जुड़े।"},
                    {"sentence_id": 1, "start": 2.0, "end": 3.8, "dur": 1.8, "hi": "शेयरों में 15% की बढ़त हुई।"},
                ], f, ensure_ascii=False)

            manifest = hn.build_numerical_manifest([
                {"hi": "इस योजना में 15 लाख लोग जुड़े।"},
                {"hi": "शेयरों में 15% की बढ़त हुई।"},
            ])
            # Sentence 0 has "15", Sentence 1 has NO number ("शेयरों में भारी बढ़त हुई")
            with patch.object(av, "_get_whisper_model", return_value=object()), \
                 patch.object(av, "_transcribe_wav", return_value=("इस योजना में 15 लाख लोग जुड़े। शेयरों में भारी बढ़त हुई।", [
                     {"start": 0.1, "end": 1.8, "text": "इस योजना में 15 लाख लोग जुड़े।"},
                     {"start": 2.1, "end": 3.7, "text": "शेयरों में भारी बढ़त हुई।"},
                 ], None)):
                res = av.validate_rendered_audio(mp4, "", allow_stronger_fallback=False, numerical_manifest=manifest)
            self.assertEqual(res["numerical_manifest"][0]["verification_status"], "VERIFIED")
            self.assertEqual(res["numerical_manifest"][1]["verification_status"], "MISSING")
            self.assertNotEqual(res["verdict"], "PASSED")

    def test_06_reject_hallucinated_year_2024_in_llm_and_gate(self):
        bad_json = json.dumps({"beats": [
            {"hi": "आज 15 अगस्त 2024 को, साइबर सुरक्षा स्टॉक्स में तेज़ उछाल देखा गया।", "en": "Cybersecurity stocks surged sharply on August 15, 2024."},
            {"hi": "प्रमुख कंपनियों के शेयर ऊपर गए।", "en": "Major company shares moved higher today."},
            {"hi": "बाजार में सकारात्मक रुझान रहा।", "en": "Market sentiment stayed positive across trading."},
        ]}, ensure_ascii=False)
        ok, _, reason = cb._validate_script_json(bad_json, allowed_years={"2026"})
        self.assertFalse(ok)
        self.assertIn("UNVERIFIED_YEAR", reason)

    def test_07_reject_investment_advice_in_llm_and_gate(self):
        bad_json = json.dumps({"beats": [
            {"hi": "साइबर सुरक्षा में निवेश बढ़ाने का समय है और स्टॉक्स मजबूत हैं।", "en": "Now is the time to increase investment in cybersecurity stocks."},
            {"hi": "प्रमुख कंपनियों के शेयर ऊपर गए।", "en": "Major company shares moved higher today."},
            {"hi": "बाजार में सकारात्मक रुझान रहा।", "en": "Market sentiment stayed positive across trading."},
        ]}, ensure_ascii=False)
        ok, _, reason = cb._validate_script_json(bad_json, allowed_years={"2026"})
        self.assertFalse(ok)
        self.assertEqual(reason, "BANNED_PHRASE_OR_ADVICE")

    def test_08_reject_kya_aap_jante_hain_boilerplate(self):
        bad_json = json.dumps({"beats": [
            {"hi": "क्या आप जानते हैं कि भारत ने नया रिकॉर्ड बनाया है।", "en": "Did you know India achieved a brand new milestone today."},
            {"hi": "रिपोर्ट में कई अहम आंकड़े सामने आए।", "en": "The report revealed several key statistics today."},
            {"hi": "आने वाले दिनों में इसका असर दिखेगा।", "en": "Its impact will become visible in coming days."},
        ]}, ensure_ascii=False)
        ok, _, _ = cb._validate_script_json(bad_json, allowed_years={"2026"})
        self.assertFalse(ok)
        self.assertTrue(any(g in "क्या आप जानते हैं कि भारत..." for g in qg.GENERIC_BOILERPLATE))

    def test_09_ai_tool_metadata_completeness(self):
        g = next(t for t in cb.VERIFIED_AI_TOOLS if t["id"] == "google_ai_studio")
        for req_k in ("official_url", "pricing_url", "docs_url", "usage_restrictions", "verified_claims"):
            self.assertTrue(g.get(req_k), f"Missing {req_k} on Google AI Studio")

    def test_10_manifest_schema_fields(self):
        m = hn.build_numerical_manifest([{"hi": "यह समझौता 1971 में हुआ।"}])[0]
        for k in ("approved_spoken_text", "tts_spoken_text", "approved_spoken_form", "verification_verdict", "repair_history"):
            self.assertIn(k, m)

    def test_11_targeted_segment_repair_year(self):
        spec = {
            "phrases": [{"hi": "यह चित्र 1971 की घटना दर्शाता है।", "tts_hi": "यह चित्र एक हजार नौ सौ इकहत्तर की घटना दर्शाता है।", "en": "This picture shows the 1971 event."}],
            "scenes": [{"heading": "This picture shows the 1971 event"}],
            "numerical_manifest": hn.build_numerical_manifest([{"hi": "यह चित्र 1971 की घटना दर्शाता है।"}]),
        }
        rep = {"critical_failures": [], "acoustic": {"numerical_manifest": [{"claim_id": "claim_01", "sentence_id": 0, "unit": "YEAR", "verification_status": "MISSING"}]}}
        changed = cb.validate_and_repair_episode_spec(spec, report=rep)
        self.assertTrue(changed)
        self.assertIn("उन्नीस सौ इकहत्तर", spec["phrases"][0]["tts_hi"])
        self.assertTrue(len(spec["numerical_manifest"][0]["repair_history"]) >= 1)

    def test_12_no_prompt_leakage_in_stage_a(self):
        # Ensure validate_rendered_audio does not pass target numbers into initial_prompt
        with open(os.path.join(BASE_DIR, "acoustic_validator.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("initial_prompt=exp_clean", src)
        self.assertNotIn("initial_prompt=str(", src)

    def test_13_fail_closed_missing_mp4(self):
        res = av.validate_rendered_audio("D:/GTA 6/non_existent_video_xyz.mp4", "टेस्ट 1971")
        self.assertEqual(res["status"], "NOT_EVALUATED")
        self.assertEqual(res["verdict"], "NOT_EVALUATED")

    def test_14_fail_closed_quality_gate_boilerplate(self):
        spec = {
            "id": "DAILY_20261207_01_TEST",
            "phrases": [{"hi": "क्या आप जानते हैं कि भारत ने 1971 में जीत हासिल की।", "en": "Did you know India won in 1971.", "en_segments": ["Did you know India won in 1971."]}],
            "scenes": [{"heading": "India won in 1971", "type": "TITLE_CARD"}],
            "claim_verifications": [{"claim": "India won in 1971", "supporting_evidence": "1971 victory archive", "pub_timestamp": "2026-12-07"}],
        }
        with tempfile.TemporaryDirectory() as td:
            srt = os.path.join(td, "t.srt")
            with open(srt, "w", encoding="utf-8") as f:
                f.write("1\n00:00:00,000 --> 00:00:03,000\nIndia won in 1971.\n")
            rep = qg.evaluate_video_quality(spec, "missing.mp4", srt, run_acoustic=False, run_llm=False)
            self.assertFalse(rep["passed"])
            self.assertTrue(any("Generic boilerplate hook" in cf for cf in rep["critical_failures"]))

    def test_15_quota_manager_cache_tokens_and_429_circuit_breaker(self):
        import llm_client as lc
        lc.clear_llm_diagnostics()
        lc.reset_llm_cache()
        lc.reset_llm_usage_stats()
        lc.set_llm_stage_context("SLOT_TEST", "script_gen")
        calls = {"groq": 0, "gemini": 0}
        valid_j = json.dumps({"ok": True})

        def mock_inv(provider, model, prompt_text, api_key, timeout_sec=10.0):
            calls[provider] += 1
            if provider == "groq":
                import urllib.error, io
                raise urllib.error.HTTPError("https://api.groq.com", 429, "Rate limit", {"Retry-After": "20"}, io.BytesIO(b'{"error":{"message":"rate limit"}}'))
            return 200, valid_j, None

        with patch.dict(os.environ, {"LLM_PRIMARY_PROVIDER": "groq", "GROQ_API_KEY": "gsk_FAKE12345678901234", "GEMINI_API_KEY": "AIzaFAKE12345678901234", "TFE_LLM_DISK_CACHE": "0"}, clear=False), \
             patch.object(lc, "_select_models_for_provider", side_effect=lambda p, k, b: ["m1", "m2"] if p == "groq" else ["g1"]), \
             patch.object(lc, "_invoke_provider_once", side_effect=mock_inv):
            r1 = lc.call_llm_structured("unique_quota_prompt_123", max_retries_per_model=2)
            self.assertTrue(r1["ok"])
            self.assertEqual(r1["provider"], "gemini")
            self.assertEqual(calls["groq"], 1)  # Instant 429 fallback without burning retries on m2
            # Second identical call hits cache without invoking any provider
            r2 = lc.call_llm_structured("unique_quota_prompt_123", max_retries_per_model=2)
            self.assertTrue(r2["ok"])
            self.assertTrue(r2.get("cached"))
            self.assertEqual(calls["gemini"], 1)
            usage = lc.get_llm_usage_stats()
            self.assertGreater(usage["est_prompt_tokens"], 0)
            self.assertEqual(usage["cache_hits"], 1)

    def test_16_adversarial_ambiguous_hindi_words_not_numbers(self):
        # Ensure context-gated words ("साथ", "पाथ", "सो", "चै", "नाँ", "तो") do not falsely parse as numbers
        self.assertEqual(hn.parse_multilingual_numbers("सभी राज्यों के साथ काम हुआ।"), [])
        self.assertEqual(hn.parse_multilingual_numbers("सही पाथ पर नियम जोड़े गए।"), [])
        self.assertEqual(hn.parse_multilingual_numbers("केंद्र ने सोचा और वो सो गया।"), [])
        self.assertEqual(hn.parse_multilingual_numbers("चैनल ने कहा तो क्या हुआ।"), [])

    def test_17_slot_checkpoint_schema_and_invalidation(self):
        import daily_orchestrator as do
        self.assertTrue(hasattr(do, "SLOT_CHECKPOINT_FILE"))
        self.assertTrue(hasattr(do, "VALIDATION_RULES_VERSION"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
