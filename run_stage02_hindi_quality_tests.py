import json
import os
import subprocess
import unittest

import content_brain as cb
import hindi_language_gate as hlg
import quality_gate as qg


class TestStage02HindiQuality(unittest.TestCase):
    def test_01_rejects_all_six_owner_cited_defective_scripts(self):
        bad_scripts = [
            "पर फ्री एपीआई की बनाएं और लामा मॉडल को कम समय में जांचें।",
            "फ्री प्लान में फ्री टियर पर डेली टोकन और आरपीएम कैप।",
            "प्रोडक्शन स्केल के लिए पेड टियर। शामिल है।",
            "इसके लिए मुफ्त डेवलपर खाता। की जरूरत होती है।",
            "नदी के पीक प्रवाह, चालीस प्रतिशत घट सकते हैं।",
            "अपने अपने ग्रामीण क्षेत्रों में तेजी से विकास कार्यों को सुनिश्चित करने की अपील की गई।",
        ]
        for s in bad_scripts:
            res = hlg.evaluate_hindi_script_quality(s)
            self.assertFalse(res["passed"], f"Expected rejection for defective script: {s}")
            self.assertTrue(len(res["defects"]) >= 1)

    def test_02_high_devanagari_ratio_does_not_qualify_broken_hindi(self):
        broken = "भारत में शिक्षा व्यवस्था। के लिए नई योजना। शामिल है।"
        res = hlg.evaluate_hindi_script_quality(broken)
        self.assertGreaterEqual(res["devanagari_ratio"], 0.90)
        self.assertFalse(res["passed"])

    def test_03_context_aware_lexicon_avoids_unsafe_global_replacement(self):
        lex = hlg.load_pronunciation_lexicon()
        self.assertEqual(lex["version"], "1.0.0")
        self.assertTrue(len(lex["entries"]) >= 17)
        # Display mode must not insert phonetic respelling कोम्मलापुड़ी or spaced ए पी आई
        txt = "नेल्लोर जिले के कोम्मलापुडी गांव में नई ड्रेनेज परियोजना शुरू हुई।"
        reps = hlg.build_script_representations(txt, factual_script="Nellore Kommalapudi drainage project")
        self.assertIn("कोम्मलापुडी", reps["display_hi"])
        self.assertNotIn("कोम्मलापुड़ी", reps["display_hi"])
        self.assertIn("कोम्मलापुड़ी", reps["tts_hi"])
        self.assertIn("जल निकासी परियोजना", reps["display_hi"])
        self.assertEqual(reps["captions_hi"], reps["display_hi"])

    def test_04_semantic_preservation_catches_number_negation_and_entity_drift(self):
        src = "लीड्स विश्वविद्यालय के अध्ययन में नदी के बहाव चालीस प्रतिशत तक कम होने की बात कही गई है और बाढ़ नहीं बढ़ेगी।"
        good = "लीड्स विश्वविद्यालय के नए अध्ययन के अनुसार नदी का तेज बहाव चालीस प्रतिशत तक कम हो सकता है और बाढ़ नहीं बढ़ेगी।"
        bad_num = "लीड्स विश्वविद्यालय के नए अध्ययन के अनुसार नदी का तेज बहाव पचास प्रतिशत तक कम हो सकता है और बाढ़ नहीं बढ़ेगी।"
        bad_neg = "लीड्स विश्वविद्यालय के नए अध्ययन के अनुसार नदी का तेज बहाव चालीस प्रतिशत तक कम हो सकता है और बाढ़ बढ़ेगी।"
        bad_ent = "नए अध्ययन के अनुसार नदी का तेज बहाव चालीस प्रतिशत तक कम हो सकता है और बाढ़ नहीं बढ़ेगी।"

        self.assertTrue(hlg.verify_semantic_preservation(src, good, required_entities=["लीड्स"])["preserved"])
        self.assertFalse(hlg.verify_semantic_preservation(src, bad_num, required_entities=["लीड्स"])["preserved"])
        self.assertFalse(hlg.verify_semantic_preservation(src, bad_neg, required_entities=["लीड्स"])["preserved"])
        self.assertFalse(hlg.verify_semantic_preservation(src, bad_ent, required_entities=["लीड्स"])["preserved"])

    def test_05_content_brain_validate_script_json_blocks_broken_hindi(self):
        bad_json = json.dumps({
            "beats": [
                {"hi": "पर फ्री एपीआई की बनाएं और इसे तुरंत चलाएं।", "en": "Create a free API key and run it immediately."},
                {"hi": "प्रोडक्शन स्केल के लिए पेड टियर। शामिल है।", "en": "Paid tier is included for production scale."},
                {"hi": "इसके लिए मुफ्त डेवलपर खाता। की जरूरत होती है।", "en": "This requires a free developer account."},
                {"hi": "क्या आप इसे आजमाएंगे?", "en": "Will you try it today?"},
            ]
        }, ensure_ascii=False)
        ok, _, reason = cb._validate_script_json(bad_json)
        self.assertFalse(ok)
        self.assertIn("HINDI_QUALITY_REJECTED", str(reason))

    def test_06_privacy_no_stage02_private_media_tracked_in_git(self):
        p = subprocess.run(
            ["git", "ls-files", "reports/v3_stage02_hindi_quality/private_audio", "reports/v3_stage02_hindi_quality/private_videos", "*.wav", "*.mp4"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(p.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
