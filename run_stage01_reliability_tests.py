"""
Stage 0.1 Regression, Known Failure Replay (Cases A, B, C), and Privacy Tests.
"""

import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave
import numpy as np

import acoustic_validator as av
import indic_audio_models as iam
import segment_narration_recovery as snr


def _write_dummy_wav(path, dur_sec=1.5, sr=24000):
    t = np.linspace(0, dur_sec, int(sr * dur_sec), endpoint=False)
    pcm = (0.15 * np.sin(2 * np.pi * 220 * t) * 32767).astype(np.int16)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


class TestStage01Reliability(unittest.TestCase):
    def test_01_known_failure_cases_a_b_c_caught_and_repaired(self):
        # Case A: "भीतर बिना रुके" -> "भीतर इन रुके"
        m_a = av.compute_narration_metrics("प्रकाश की किरणें इन रेशों के भीतर बिना रुके चलती हैं।", "प्रकाश की किरणें इन रेशों के भीतर इन रुके चलती हैं।")
        self.assertIn("बिना->इन", m_a["entity_role_mismatches"])
        rep_a, s_a, sp_a = snr.build_repair_candidate("प्रकाश की किरणें इन रेशों के भीतर बिना रुके चलती हैं।", 1)
        self.assertIn(", बिना", rep_a)
        self.assertEqual(s_a, 101)

        # Case B: "बड़े भाई का नाम आरव था" -> "बड़े भाई का नाम आरोह था"
        m_b = av.compute_narration_metrics("बड़े भाई का नाम आरव था।", "बड़े भाई का नाम आरोह था।")
        self.assertGreater(m_b["wer"], 0.0)
        with tempfile.TemporaryDirectory() as td:
            wp = os.path.join(td, "b.wav")
            _write_dummy_wav(wp)
            with patch.object(iam, "transcribe_hindi_wav", return_value="बड़े भाई का नाम आरोह था।"):
                vb = snr.validate_segment_audio(wp, "बड़े भाई का नाम आरव था।")
            self.assertFalse(vb["passed"])
            self.assertIn("NAME_MISMATCH:आरव", vb["reason"])
        rep_b, _, _ = snr.build_repair_candidate("बड़े भाई का नाम आरव था।", 1)
        self.assertIn("नाम, आरव, था", rep_b)

        # Case C: "तुरंत फल देखना चाहता था" -> "थुल फल देखना चाहता था"
        m_c = av.compute_narration_metrics("वह तुरंत फल देखना चाहता था।", "वह थुल फल देखना चाहता था।")
        self.assertIn("तुरंत->थुल", m_c["entity_role_mismatches"])
        rep_c, s_c, sp_c = snr.build_repair_candidate("वह तुरंत फल देखना चाहता था।", 2)
        self.assertIn("फौरन", rep_c)
        self.assertEqual(s_c, 202)
        self.assertLess(sp_c, 1.0)

    def test_02_accepted_segments_never_regenerated_and_only_failed_repaired(self):
        segs = [
            "पहला वाक्य बिल्कुल साफ और सही है।",
            "बड़े भाई का नाम आरव था और वह तुरंत फल देखना चाहता था।",
            "तीसरा वाक्य भी पूरी तरह सही है।",
        ]
        synth_calls = []
        with tempfile.TemporaryDirectory() as td:
            out_wav = os.path.join(td, "full.wav")

            def fake_synth(text, out_p, **kw):
                synth_calls.append((os.path.basename(out_p), text, kw.get("seed")))
                _write_dummy_wav(out_p)
                return out_p, 1.5

            def fake_transcribe(wav_p, **kw):
                bn = os.path.basename(wav_p)
                if "seg_00" in bn:
                    return segs[0]
                if "seg_02" in bn:
                    return segs[2]
                if "seg_01_v0" in bn:
                    return "बड़े भाई का नाम आरोह था और वह थुल फल देखना चाहता था।"  # Simulate Case B+C failure
                return segs[1]  # Repaired seg_01 passes

            with patch.object(iam, "get_indicf5_tts"), patch.object(iam, "unload_indicf5_tts"), \
                 patch.object(iam, "get_indic_conformer_asr"), patch.object(iam, "unload_indic_conformer_asr"), \
                 patch.object(iam, "synthesize_hindi_wav", side_effect=fake_synth), \
                 patch.object(iam, "transcribe_hindi_wav", side_effect=fake_transcribe):
                res = snr.synthesize_and_recover_segments(segs, td, out_wav, validate_full_after_assembly=False)

            self.assertTrue(res["passed"])
            self.assertFalse(res["first_attempt_passed"])
            self.assertEqual(res["initial_failed_segments"], 1)
            self.assertEqual(res["repaired_segments"], 1)
            self.assertEqual(res["retry_count"], 1)
            # Only 3 initial + 1 repair = 4 synthesis calls (seg_00 and seg_02 NOT regenerated)
            self.assertEqual(len(synth_calls), 4)
            self.assertTrue(all("seg_01" in c[0] for c in synth_calls[3:]))

    def test_03_exhausted_retry_budget_blocks_episode(self):
        segs = ["पहला वाक्य सही है।", "यह वाक्य हमेशा खराब रहता है।"]
        with tempfile.TemporaryDirectory() as td:
            out_wav = os.path.join(td, "blocked.wav")
            def fake_synth(text, out_p, **kw):
                _write_dummy_wav(out_p)
                return out_p, 1.5
            def fake_transcribe(wav_p, **kw):
                if "seg_00" in os.path.basename(wav_p):
                    return segs[0]
                return "असंबद्ध गलत शब्द"  # Always corrupt
            with patch.object(iam, "get_indicf5_tts"), patch.object(iam, "unload_indicf5_tts"), \
                 patch.object(iam, "get_indic_conformer_asr"), patch.object(iam, "unload_indic_conformer_asr"), \
                 patch.object(iam, "synthesize_hindi_wav", side_effect=fake_synth), \
                 patch.object(iam, "transcribe_hindi_wav", side_effect=fake_transcribe):
                res = snr.synthesize_and_recover_segments(segs, td, out_wav, max_repairs_per_segment=2, validate_full_after_assembly=False)
            self.assertFalse(res["passed"])
            self.assertIn("SEGMENT_RECOVERY_EXHAUSTED", res["reason"])
            self.assertFalse(os.path.exists(out_wav))

    def test_04_changed_factual_meaning_rejected(self):
        ok1, _ = snr.validate_semantic_equivalence("इसमें 15 प्रतिशत वृद्धि हुई।", "इसमें 25 प्रतिशत वृद्धि हुई।")
        ok2, _ = snr.validate_semantic_equivalence("यह बिना इंटरनेट चलता है।", "यह इंटरनेट से चलता है।")
        self.assertFalse(ok1)
        self.assertFalse(ok2)

    def test_05_privacy_no_private_wavs_or_secrets_in_git(self):
        out = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout
        for forbidden in (".env", "youtube_token.json", "assets/reference_voice_hi.wav", "private_audio"):
            self.assertNotIn(forbidden, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
