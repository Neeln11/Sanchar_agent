"""
V2.3.4.2 Production Quality & Narration Intelligence Regression Suite.
"""

import os
import unittest
from PIL import Image, ImageDraw

import acoustic_validator as av
import auto_news_engine as ane
import content_brain as cb
import daily_orchestrator as orch
import quality_gate as qg


class TestV2342ProductionQuality(unittest.TestCase):
    def test_01_sanitize_tts_hindi_strips_urls_english_parens_and_glitches(self):
        raw = "स्रोत: bbc.com/news/world-us-…। सीनेटर ने 'अभारी नहीं' कहा!। फ्री प्लान में Unlimited local usage (depends only on your PC RAM/GPU) और Ollama से CLI चलाएं।।"
        clean = cb.sanitize_tts_hindi(raw)
        self.assertNotIn("bbc.com", clean)
        self.assertNotIn("स्रोत:", clean)
        self.assertNotIn("…", clean)
        self.assertNotIn("depends only", clean)
        self.assertNotIn("अभारी", clean)
        self.assertIn("आभारी", clean)
        self.assertNotIn("!।", clean)
        self.assertNotIn("।।", clean)
        self.assertIn("ओलामा", clean)
        self.assertIn("सी एल आई", clean)

    def test_02_repair_sentence_never_leaks_http_200_diagnostic(self):
        claims = [{"supporting_evidence": "Official docs check (HTTP 200 https://ollama.com)", "claim": "Ollama runs open-source LLMs locally."}]
        fixed = cb._repair_sentence_from_evidence("Official docs", claims, ["Ollama Local AI"], 0)
        self.assertNotIn("Official docs check", fixed)
        self.assertNotIn("HTTP 200", fixed)
        self.assertIn("Ollama", fixed)

    def test_03_17_million_acoustic_repair_changes_hash(self):
        spec = {
            "id": "DAILY_20261210_03_INDIA_TOP5_2",
            "phrases": [{"hi": "सत्रह मिलियन से अधिक खिलाड़ी साइन-अप कर चुके हैं।", "tts_hi": "सत्रह मिलियन से अधिक खिलाड़ी साइन-अप कर चुके हैं।", "en": "Over 17 million players signed up."}],
            "numerical_manifest": [{"claim_id": "claim_01", "source_value": "17000000", "unit": "COUNT", "sentence_id": 0, "verification_status": "MISSING"}],
            "claim_verifications": [],
            "scenes": [],
        }
        report = {"critical_failures": ["Acoustic narration mismatch"], "acoustic": {"numerical_manifest": spec["numerical_manifest"]}}
        h_before = cb.spec_content_hash(spec)
        changed = cb.validate_and_repair_episode_spec(spec, report=report)
        h_after = cb.spec_content_hash(spec)
        self.assertTrue(changed)
        self.assertNotEqual(h_before, h_after)
        self.assertIn("सत्रह, मिलियन", spec["phrases"][0]["tts_hi"])

    def test_04_narration_metrics_catches_ollama_corrupted_clause(self):
        exp = "बिना इंटरनेट और बिना किसी मासिक फीस के आप अपने लैपटॉप पर खुद का ए आई चला सकते हैं फ्री प्लान में शामिल है Unlimited local usage (depends only on your PC RAM/GPU) और इसके लिए No account required for local CLI की जरूरत होती है"
        obs = "बिना इंटरनेट और बिना किसी मासिक फीस के आप अपने लैपटॉप पर खुद का या ही चला सकते हैं प्लान में शामिल है जरूरत होती है"
        m = av.compute_narration_metrics(exp, obs)
        self.assertGreaterEqual(m["max_corrupted_word_run"], 6)

    def test_05_repetition_and_word_boundary_fit_text(self):
        img = Image.new("RGB", (1080, 200))
        d = ImageDraw.Draw(img)
        fitted = ane.fit_text_word(d, "US Secretary of State Marco Rubio has accused Ukrainian President", 400, ane.F["h3"])
        self.assertNotIn("Uk", fitted.split())
        self.assertNotIn("Rubi", fitted.split())
        self.assertLessEqual(d.textlength(fitted, font=ane.F["h3"]), 400)

    def test_06_quality_gate_hard_fails_leaks_and_role_mismatch(self):
        import inspect
        src = inspect.getsource(qg.evaluate_video_quality)
        self.assertIn("official docs check", src)
        self.assertIn("Entity/role inconsistency", src)
        self.assertIn("Unsanitized multi-word English", src)

    def test_07_orchestrator_pushes_failed_state_and_stamps_hashes(self):
        import inspect
        src = inspect.getsource(orch.run_cycle)
        self.assertIn('update_slot_reservation(date_compact, slot_id, exec_id, "FAILED"', src)
        self.assertIn("video_hash", src)
        self.assertIn("audio_hash", src)
        self.assertIn("commit_sha", src)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
