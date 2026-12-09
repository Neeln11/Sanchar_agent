"""Phase 1-3 targeted regression tests for V2.3.4 audio integration & numerical correctness."""

import json
import os
import unittest
from unittest.mock import patch

import acoustic_validator as av
import hindi_numbers as hn
import indic_audio_models as iam


class TestV234Integration(unittest.TestCase):
    def test_01_pinned_40char_revisions(self):
        self.assertEqual(iam.INDICF5_REVISION, "fb652a96e508091045890dae5bb99fe511facbcf")
        self.assertEqual(iam.INDIC_CONFORMER_REVISION, "2a77d305038dfc502fd9464e7d028b90381976cb")

    def test_02_hindi_spelling_variants_pandrah_saintalis(self):
        self.assertEqual(hn.parse_multilingual_numbers("इस योजना से पन्द्रह लाख किसानों को लाभ मिलेगा"), ["15"])
        self.assertEqual(hn.parse_multilingual_numbers("पंद्रह अगस्त उन्नीस सौ सैतालीस को आज़ादी मिली"), ["15", "1947"])

    def test_03_decimal_components_not_independent_claims(self):
        nums = hn.parse_multilingual_numbers("सड़क की लंबाई चौदह दशमलव सात आठ किलोमीटर है।")
        self.assertEqual(nums, ["14.78"])

    def test_04_incomplete_year_1900_rejected_for_1947(self):
        manifest = hn.build_numerical_manifest([{"hi": "उन्नीस सौ सैंतालीस में भारत आजाद हुआ।"}])
        with patch.object(av, "_get_whisper_model", return_value="m"), \
             patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
             patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
             patch.object(av, "_transcribe_wav", return_value=("उन्नीस सौ में भारत आजाद हुआ", [], None)):
            res = av.validate_rendered_audio("dummy.mp4", "उन्नीस सौ सैंतालीस में भारत आजाद हुआ।", model_size="tiny", allow_stronger_fallback=False, numerical_manifest=manifest)
        self.assertEqual(res["verdict"], "FAILED")
        self.assertEqual(res["numerical_manifest"][0]["verification_verdict"], "MISMATCH")

    def test_05_unit_mismatch_rejected(self):
        manifest = hn.build_numerical_manifest([{"hi": "इस योजना में 15 करोड़ रुपये मिले।"}])
        with patch.object(av, "_get_whisper_model", return_value="m"), \
             patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
             patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
             patch.object(av, "_transcribe_wav", return_value=("इस योजना में 15 प्रतिशत ब्याज मिला", [], None)):
            res = av.validate_rendered_audio("dummy.mp4", "इस योजना में 15 करोड़ रुपये मिले।", model_size="tiny", allow_stronger_fallback=False, numerical_manifest=manifest)
        self.assertEqual(res["verdict"], "FAILED")
        self.assertIn("15", res["unit_mismatches"])

    def test_06_negation_polarity_mismatch_rejected(self):
        manifest = hn.build_numerical_manifest([{"hi": "15 लाख किसानों को लाभ मिलेगा।"}])
        with patch.object(av, "_get_whisper_model", return_value="m"), \
             patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
             patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
             patch.object(av, "_transcribe_wav", return_value=("15 लाख किसानों को लाभ नहीं मिलेगा", [], None)):
            res = av.validate_rendered_audio("dummy.mp4", "15 लाख किसानों को लाभ मिलेगा।", model_size="tiny", allow_stronger_fallback=False, numerical_manifest=manifest)
        self.assertEqual(res["verdict"], "FAILED")
        self.assertIn("15", res["negation_mismatches"])

    def test_07_unexpected_extra_number_rejected(self):
        manifest = hn.build_numerical_manifest([{"hi": "1971 में भारत ने युद्ध जीता।"}])
        with patch.object(av, "_get_whisper_model", return_value="m"), \
             patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
             patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
             patch.object(av, "_transcribe_wav", return_value=("1971 और 2024 में भारत ने युद्ध जीता", [], None)):
            res = av.validate_rendered_audio("dummy.mp4", "1971 में भारत ने युद्ध जीता।", model_size="tiny", allow_stronger_fallback=False, numerical_manifest=manifest)
        self.assertEqual(res["verdict"], "FAILED")
        self.assertIn("2024", res["unexpected_numbers"])

    def test_08_commercial_voice_safety_blocks_edge_tts_ref(self):
        ok, reason = iam.is_reference_voice_commercially_cleared("D:/GTA 6/benchmark_audio/pos_01_single_digit_clean_voice.wav")
        self.assertFalse(ok)
        self.assertIn("edge-tts", reason.lower())
        with patch.dict(os.environ, {"TFE_REFERENCE_VOICE_WAV": "", "TFE_REFERENCE_VOICE_TEXT": ""}, clear=False):
            with self.assertRaises(iam.CommercialVoiceLicenseError):
                iam.resolve_reference_voice(require_commercial=True)

    def test_09_empty_manifest_with_indefinite_ek_passes(self):
        txt = "एयरोस्पेस दिग्गज एयरबस ने भारत को दुनिया के सबसे कठिन बाजारों में से एक बताया है।"
        manifest = hn.build_numerical_manifest([{"hi": txt}])
        self.assertEqual(manifest, [])
        with patch.object(av, "_get_whisper_model", return_value="m"), \
             patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
             patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
             patch.object(av, "_transcribe_wav", return_value=(txt, [], None)):
            res = av.validate_rendered_audio("dummy.mp4", txt, model_size="tiny", allow_stronger_fallback=False, numerical_manifest=manifest)
        self.assertEqual(res["verdict"], "PASSED")
        self.assertEqual(res["expected_numbers"], [])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestV234Integration)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    out = {
        "total": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors),
        "failed": len(result.failures) + len(result.errors),
    }
    with open("D:/GTA 6/reports/v234_final_integration/NUMERICAL_PARSER_REGRESSION.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    raise SystemExit(0 if result.wasSuccessful() else 1)
