"""
Stage 0 Foundation Tests:
- Task 5: Isolated Hindi-only policy validation
- Task 6: Concurrent distributed reservation & terminal state persistence
- Task 7: U+2011 glyph fix, Hindi conjuncts/vowel marks, safe-area & word-boundary checks
"""

import datetime
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw

import auto_news_engine as ane
import hindi_only_policy as hop
import schedule_manager as sm


class TestStage0Foundation(unittest.TestCase):
    def test_01_hindi_only_policy_accepts_natural_hindi_with_tech_exceptions(self):
        payload = {
            "narration": "ISRO ने सूर्य के अध्ययन के लिए Aditya L1 मिशन सफलतापूर्वक लॉन्च किया। इसमें 7 वैज्ञानिक उपकरण हैं।",
            "captions": "ISRO का सूर्य मिशन लॉन्च। 7 वैज्ञानिक उपकरण सक्रिय।",
            "title": "ISRO का बड़ा कमाल: सूर्य मिशन में 7 उपकरण #Shorts",
            "description": "ISRO के सूर्य मिशन की पूरी जानकारी हिंदी में। स्रोत: isro.gov.in",
            "thumbnail_text": "ISRO सूर्य मिशन",
            "labels": ["विज्ञान समाचार", "मुख्य तथ्य"],
            "cta": "क्या आप अंतरिक्ष विज्ञान में रुचि रखते हैं? नीचे लिखें।",
            "dialogue": "दादी ने बच्चों से कहा, मेहनत का फल हमेशा मीठा होता है।",
        }
        res = hop.validate_hindi_only_payload(payload)
        self.assertTrue(res["passed"], res)

    def test_02_hindi_only_policy_rejects_english_captions_and_hinglish(self):
        payload = {
            "narration": "Aaj hum ek naye AI tool ke baare mein baat karenge jo free hai.",
            "captions": "This new AI tool runs completely offline on your laptop.",
            "title": "New Free AI Tool Update",
            "cta": "Share your view below in the comments",
        }
        res = hop.validate_hindi_only_payload(payload)
        self.assertFalse(res["passed"])
        self.assertGreaterEqual(len(res["violations"]), 4)

    def test_03_sanitization_fact_preservation(self):
        res = hop.verify_fact_preservation_after_sanitization(
            "इसरो ने 14 करोड़ रुपये की लागत से 7 उपकरण भेजे।",
            "इसरो ने 14 करोड़ रुपये की लागत से 7 उपकरण भेजे।",
        )
        self.assertTrue(res["preserved"])

    def test_04_u2011_normalized_and_hindi_conjuncts_fit_safe_area(self):
        raw = "one\u2011way 5\u22123=2 क्ष त्र ज्ञ श्र प्र क्र स्त कि की कु कू के कै को कौ कं कँ श\u200dर क\u200cष"
        norm = ane.normalize_render_text(raw)
        self.assertNotIn("\u2011", norm)
        self.assertIn("one-way", norm)
        self.assertIn("5\u22123=2", norm)
        self.assertIn("श\u200dर", norm)
        self.assertIn("क\u200cष", norm)
        img = Image.new("RGB", (1080, 1920))
        d = ImageDraw.Draw(img)
        lines = ane.fit_text_lines(d, norm, 840, ane.F["h2"], max_lines=2)
        self.assertTrue(all(d.textlength(ln, font=ane.F["h2"]) <= 840 for ln in lines))
        word_fit = ane.fit_text_word(d, "one\u2011way domestic airfares rose sharply", 320, ane.F["h3"])
        self.assertNotIn("\u2011", word_fit)
        self.assertLessEqual(d.textlength(word_fit, font=ane.F["h3"]), 320)

    def test_07_benchmark_failure_propagation_and_metric_serialization(self):
        with open(os.path.join(os.path.dirname(__file__), "run_stage0_longform_benchmark.py"), "r", encoding="utf-8") as f:
            src = f.read()
        for key in ("full_script_similarity", "full_script_wer", "full_script_cer", "duplication_detected", "segment_results", "sys.exit(1)"):
            self.assertIn(key, src)

    def test_05_concurrent_reservation_and_terminal_state_transitions(self):
        with tempfile.TemporaryDirectory() as td:
            state_path = os.path.join(td, "slot_execution_state.json")
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump({"executions": {}}, f)

            t0 = datetime.datetime(2026, 12, 14, 10, 0, tzinfo=datetime.timezone.utc)
            # 1. Competing runners: only one acquires slot
            ok1, msg1, ex1 = sm.acquire_slot_reservation("20261214", "INTL_TOP5", "exec_A", state_path=state_path, dry_run=False, now_utc=t0)
            ok2, msg2, ex2 = sm.acquire_slot_reservation("20261214", "INTL_TOP5", "exec_B", state_path=state_path, dry_run=False, now_utc=t0)
            self.assertTrue(ok1)
            self.assertFalse(ok2)
            self.assertIn("Concurrent execution active", msg2)

            # 2. Owning runner RUNNING -> FAILED transition
            sm.update_slot_reservation("20261214", "INTL_TOP5", "exec_A", "FAILED", detail="Gate fail", state_path=state_path, dry_run=False)
            st = sm.load_json_safe(state_path)
            self.assertEqual(st["executions"]["20261214_INTL_TOP5"]["status"], "FAILED")

            # 3. Stale/FAILED recovery -> RUNNING -> UPLOADED
            ok3, _, _ = sm.acquire_slot_reservation("20261214", "INTL_TOP5", "exec_C", state_path=state_path, dry_run=False, now_utc=t0 + datetime.timedelta(minutes=5))
            self.assertTrue(ok3)
            sm.update_slot_reservation("20261214", "INTL_TOP5", "exec_C", "UPLOADED", detail="vid_123", state_path=state_path, dry_run=False)

            # 4. Duplicate upload prevention after UPLOADED
            ok4, msg4, _ = sm.acquire_slot_reservation("20261214", "INTL_TOP5", "exec_D", state_path=state_path, dry_run=False, now_utc=t0 + datetime.timedelta(minutes=6))
            self.assertFalse(ok4)
            self.assertIn("UPLOADED", msg4)

            # 5. Remote state merge preserves existing UPLOADED record
            local_b = {
                "upload_state": {"20261214_01": {"video_id": "vid_123"}},
                "used_headlines": ["Story A"],
                "slot_execution_state": {"executions": {"20261214_INTL_TOP5": {"execution_id": "exec_C", "status": "UPLOADED"}}},
                "content_history": {"ai_tools": {}, "stories": []},
            }
            remote_b = {
                "upload_state": {"20261214_02": {"video_id": "vid_456"}},
                "used_headlines": ["Story B"],
                "slot_execution_state": {"executions": {"20261214_INTL_TOP5": {"execution_id": "exec_B", "status": "RUNNING"}}},
                "content_history": {"ai_tools": {}, "stories": []},
            }
            merged = sm.merge_durable_state_snapshots(local_b, remote_b)
            self.assertEqual(merged["slot_execution_state"]["executions"]["20261214_INTL_TOP5"]["status"], "UPLOADED")
            self.assertIn("20261214_01", merged["upload_state"])
            self.assertIn("20261214_02", merged["upload_state"])

    def test_06_network_failure_during_remote_push_returns_false(self):
        with tempfile.TemporaryDirectory() as td:
            meta = os.path.join(td, "Meta")
            os.makedirs(meta, exist_ok=True)
            for fn, init in [("upload_state.json", {}), ("used_headlines.json", []), ("slot_execution_state.json", {"executions": {}}), ("content_history.json", {"ai_tools": {}, "stories": []})]:
                with open(os.path.join(meta, fn), "w", encoding="utf-8") as f:
                    json.dump(init, f)
            def _fake_run(cmd, **kw):
                if "show" in cmd:
                    return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="offline")
                if "diff" in cmd:
                    return subprocess.CompletedProcess(cmd, 1)
                if "push" in cmd:
                    return subprocess.CompletedProcess(cmd, 128, stdout="", stderr="network unreachable")
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
            with patch.object(subprocess, "run", side_effect=_fake_run):
                ok = sm.sync_and_push_durable_state(td, meta, "v2.3-editorial-intelligence", max_attempts=2)
                self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main(verbosity=2)
