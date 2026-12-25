"""
Stage 1.1.1 Dedicated Unit Test Suite for Feedback-Guided Script Revision Controller.
ALL provider responses are explicitly MOCKED for fast deterministic unit verification.
Tests all 12 scenarios required by Section 8, plus adversarial stop-word checks.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import hindi_language_gate as hlg
import script_revision_controller as src


def _valid_script_dict():
    return {
        "title_hi": "आसमान नीला क्यों दिखाई देता है?",
        "candidate_hooks": [
            {"hook_type": "curiosity_question", "hi": "क्या आपने कभी सोचा है कि ऊपर आसमान नीला ही क्यों चमकता है?"},
            {"hook_type": "surprising_fact", "hi": "सूरज की सफेद रोशनी असल में कई रंगों से बनी होती है।"},
            {"hook_type": "contrast_lead", "hi": "प्रकाश सफेद आता है पर आकाश नीला दिखता है।"},
            {"hook_type": "mystery_lead", "hi": "वायुमंडल की हवा में रंगों का एक अनोखा खेल छिपा है।"},
            {"hook_type": "metric_lead", "hi": "छोटी तरंगें लंबी तरंगों से अधिक बिखरती हैं।"},
        ],
        "body_beats": [
            "सूरज से आने वाली सफेद रोशनी असल में इंद्रधनुष के अलग-अलग रंगों का मिश्रण होती है।",
            "जब यह प्रकाश धरती के वायुमंडल में प्रवेश करता है, तो यह गैस के बेहद छोटे कणों से टकराता है।",
            "नीले रंग की तरंगें लाल रंग की तुलना में छोटी होती हैं इसलिए वे चारों दिशाओं में ज्यादा बिखरती हैं।",
            "इसी बिखराव के कारण दिन के समय हमें अपने चारों तरफ फैला हुआ आसमान चमकीला नीला दिखाई देता है।",
            "वैज्ञानिक इस पूरी प्राकृतिक घटना को प्रकाश प्रकीर्णन कहते हैं जो हर साफ दिन को खास बनाती है।",
            "प्रकृति और विज्ञान का यह खूबसूरत नियम आपकी आंखों तक हर पल पहुंचता रहता है।",
        ],
    }


class TestScriptRevisionController(unittest.TestCase):
    def test_01_valid_first_attempt(self):
        out = src.run_feedback_guided_generation("init", "Rayleigh scattering makes daytime sky blue.", lambda p: _valid_script_dict(), episode_id="u01")
        self.assertTrue(out["passed"])
        self.assertEqual(out["terminal_reason"], "PASSED_FIRST_ATTEMPT")
        self.assertEqual(len(out["execution_log"]["attempts"]), 1)

    def test_02_grammar_failure_repaired(self):
        bad = _valid_script_dict()
        bad["body_beats"][0] = "छात्रों ने मिलकर यह विज्ञान मॉडल बनाता है।"
        calls = {"n": 0}
        def mock_llm(prompt):
            calls["n"] += 1
            if calls["n"] == 1:
                return bad
            self.assertIn("GRAMMAR_MISMATCH", prompt)
            return _valid_script_dict()
        out = src.run_feedback_guided_generation("init", "evidence", mock_llm, episode_id="u02")
        self.assertTrue(out["passed"])
        self.assertEqual(out["terminal_reason"], "PASSED_AFTER_REVISION_1")

    def test_03_missing_title_concept_repaired(self):
        bad = _valid_script_dict()
        bad["title_hi"] = "आसमान नीला और सूर्यास्त लाल क्यों होता है?"
        calls = {"n": 0}
        def mock_llm(prompt):
            calls["n"] += 1
            if calls["n"] == 1:
                return bad
            self.assertIn("TITLE_CONCEPT_MISSING", prompt)
            fixed = _valid_script_dict()
            fixed["title_hi"] = "आसमान नीला और सूर्यास्त लाल क्यों होता है?"
            fixed["body_beats"][4] = "शाम को सूर्यास्त के समय लंबा रास्ता तय करने से लाल तरंगें हमारी आंखों तक पहुंचती हैं।"
            return fixed
        out = src.run_feedback_guided_generation("init", "Rayleigh scattering", mock_llm, episode_id="u03")
        self.assertTrue(out["passed"])

    def test_04_excessive_duration_corrected(self):
        bad = _valid_script_dict()
        bad["body_beats"] = bad["body_beats"] + bad["body_beats"]  # way too long
        calls = {"n": 0}
        def mock_llm(prompt):
            calls["n"] += 1
            if calls["n"] == 1:
                return bad
            self.assertIn("DURATION_OUT_OF_WINDOW", prompt)
            return _valid_script_dict()
        out = src.run_feedback_guided_generation("init", "evidence", mock_llm, episode_id="u04")
        self.assertTrue(out["passed"])

    def test_05_non_repairable_defect_aborts(self):
        errs = src.build_structured_errors(["MISSING_RELIABLE_EVIDENCE"], evidence_text="")
        self.assertFalse(errs[0]["repairable"])
        self.assertEqual(errs[0]["severity"], "CRITICAL")

    def test_06_revision_limit_exhausted(self):
        bad = _valid_script_dict()
        bad["body_beats"][0] = "पक्षी आकाश में उड़ते हैं है और गीत गाते हैं।"
        out = src.run_feedback_guided_generation("init", "ev", lambda p: bad, max_revisions=2, episode_id="u06")
        self.assertFalse(out["passed"])
        self.assertEqual(out["terminal_reason"], "REVISION_LIMIT_EXHAUSTED")
        self.assertEqual(len(out["execution_log"]["attempts"]), 3)

    def test_07_provider_error_fails_closed_no_fixture(self):
        def mock_429(p):
            raise RuntimeError("HTTP 429 RATE_LIMITED")
        out = src.run_feedback_guided_generation("init", "ev", mock_429, episode_id="u07")
        self.assertFalse(out["passed"])
        self.assertIn("PROVIDER_ERROR", out["terminal_reason"])

    def test_08_invalid_json_recovered(self):
        calls = {"n": 0}
        def mock_llm(p):
            calls["n"] += 1
            return "not json" if calls["n"] == 1 else _valid_script_dict()
        out = src.run_feedback_guided_generation("init", "ev", mock_llm, episode_id="u08")
        self.assertTrue(out["passed"])

    def test_09_fd23_and_fd27_now_caught(self):
        r23 = hlg.evaluate_hindi_script_quality("पक्षी आकाश में उड़ते हैं है और गीत गाते हैं।", allow_llm_eval=False)
        r27 = hlg.evaluate_hindi_script_quality("छात्रों ने मिलकर यह विज्ञान मॉडल बनाता है।", allow_llm_eval=False)
        self.assertFalse(r23["passed"])
        self.assertFalse(r27["passed"])

    def test_10_fv01_fv04_fv19_now_pass(self):
        s01 = "पेंगुइन उड़ क्यों नहीं पाते हैं? उनके पंख समय के साथ मजबूत चप्पू जैसे बन गए हैं ताकि वे बर्फीले पानी में तेजी से तैर सकें। इससे उन्हें शिकार पकड़ने और ठंड से बचने में मदद मिलती है।"
        s04 = "लोहे में जंग क्यों लग जाता है? नमी और हवा की ऑक्सीजन के संपर्क में आने पर लोहे की सतह पर रासायनिक क्रिया होती है। धीरे-धीरे यही भूरा ऑक्साइड लोहे को कमजोर कर देता है।"
        s19 = "चमगादड़ अंधेरे में रास्ते कैसे खोजते हैं? वे मुंह या नाक से उच्च आवृत्ति की ध्वनि तरंगें छोड़ते हैं जो वस्तुओं से टकराकर लौटती हैं। उन प्रतिध्वनियों से वे आसपास की स्थिति का सटीक अनुमान लगा लेते हैं।"
        self.assertTrue(hlg.evaluate_hindi_script_quality(s01, title="पेंगुइन उड़ क्यों नहीं पाते?", allow_llm_eval=False)["passed"])
        self.assertTrue(hlg.evaluate_hindi_script_quality(s04, title="लोहे में जंग क्यों लगता है?", allow_llm_eval=False)["passed"])
        self.assertTrue(hlg.evaluate_hindi_script_quality(s19, title="चमगादड़ अंधेरे में कैसे देखते हैं?", allow_llm_eval=False)["passed"])

    def test_11_adversarial_stopword_negation_preserved(self):
        res = hlg.check_title_question_coverage("बिना हवा के आवाज क्यों नहीं आती?", "हवा में आवाज की तरंगें चलती हैं।")
        self.assertFalse(res["passed"])
        self.assertIn("MISSING_TITLE_NEGATION", res["material_flags"])

    def test_12_deterministic_fixes_strip_ellipsis_and_digits(self):
        raw = _valid_script_dict()
        raw["body_beats"][0] = "इस शोध में 146,000 वर्ष पहले के संकेत मिले…"
        fixed = src.apply_deterministic_fixes(raw)
        self.assertIn("एक लाख छियालीस हजार", fixed["body_beats"][0])
        self.assertNotIn("…", fixed["body_beats"][0])

    def test_13_real_boundary_validator_no_unknown_error(self):
        bad = _valid_script_dict()
        bad["body_beats"][0] = "यह आश्चर्यजनक संबंध इन enigmatic cosmic वस्तुओं को समझाता है।"
        ev = src.evaluate_script_candidate(bad, evidence_text="May explain strange objects.")
        self.assertFalse(ev["passed"])
        codes = [e["error_code"] for e in ev["errors"]]
        self.assertFalse(any("unknown" in c for c in codes), f"Found unknown boundary error: {codes}")

    def test_14_hindi_only_rejects_enigmatic_cosmic_leak(self):
        import hindi_only_policy as hop
        res = hop.validate_hindi_only_payload({
            "narration": "यह आश्चर्यजनक वैज्ञानिक संबंध इन enigmatic cosmic वस्तुओं के कथित गायब होने के रहस्य को समझाने में मदद कर सकता है। " * 2
        })
        self.assertFalse(res["passed"])
        self.assertTrue(any("enigmatic" in v or "cosmic" in v for v in res["violations"]))

    def test_15_scientific_uncertainty_overclaim_caught(self):
        res = hlg.check_scientific_and_editorial_quality(
            "यह अत्यंत पतली कार्बन परत ही वह छिपा रहस्य है जो जीवन की उत्पत्ति को समझाता है।",
            evidence_text="Scientists discover tiny sparks that may have started life on Earth.",
        )
        self.assertFalse(res["passed"])
        self.assertIn("UNSUPPORTED_SCIENTIFIC_CERTAINTY_OVERCLAIM", res["issues"])

    def test_16_immutable_topic_identity_blocks_substitution(self):
        import topic_identity as ti
        orig = ti.build_topic_identity("s111_auto_b1", "roman_scrolls", "https://sciencedaily.com/releases/scrolls.htm", "Herculaneum Roman scrolls lead ink.")
        sub = ti.build_topic_identity("s111_auto_b1", "sleep_habits", "https://sciencedaily.com/releases/sleep.htm", "3 common sleep habits aging brain.")
        chk = ti.verify_same_topic_identity(orig, sub)
        self.assertFalse(chk["matched"])
        self.assertIn("TOPIC_IDENTITY_MISMATCH", chk["reason"])
        same = ti.verify_same_topic_identity(orig, ti.build_topic_identity("s111_auto_b1", "roman_scrolls", "https://sciencedaily.com/releases/scrolls.htm/", "Herculaneum Roman scrolls lead ink.", candidate_version=2))
        self.assertTrue(same["matched"])

    def test_17_calibrated_duration_accepts_31s_est_keeps_30_60_actual(self):
        # 31.39s est maps to ~34.5s actual rendered MP4, so min_dur=29.5 accepts it
        d = _valid_script_dict()
        d["body_beats"] = d["body_beats"][:5]
        ev = src.evaluate_script_candidate(d, evidence_text="Rayleigh scattering sky blue.")
        self.assertGreaterEqual(ev["est_duration_sec"], 29.5)
        # Actual MP4 gate remains strictly 30.0-60.0s
        ok_low, _ = hlg.validate_duration_30_60s(29.0)
        ok_hi, _ = hlg.validate_duration_30_60s(61.0)
        self.assertFalse(ok_low)
        self.assertFalse(ok_hi)

    def test_18_capitalized_english_phrase_blocked(self):
        import hindi_only_policy as hop
        res = hop.validate_hindi_only_payload({
            "narration": "यह आश्चर्यजनक संबंध इन Enigmatic Cosmic वस्तुओं के रहस्य को समझाने में मदद कर सकता है। " * 2
        })
        self.assertFalse(res["passed"])
        self.assertTrue(any("Enigmatic" in v or "Cosmic" in v for v in res["violations"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
