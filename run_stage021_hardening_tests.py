import json
import os
import subprocess
import unittest

import acoustic_validator as av
import hindi_language_gate as hlg


class TestStage021Hardening(unittest.TestCase):
    def test_01_reproduces_and_fixes_p05_p06_p10_false_acceptances(self):
        # Previously corrupted outputs must be rejected
        self.assertFalse(hlg.evaluate_hindi_script_quality("जंगलों की जंगलों को फिर से बसाने से नदी का तेज बहाव चालीस प्रतिशत घट सकता है।")["passed"])
        self.assertFalse(hlg.evaluate_hindi_script_quality("वैज्ञानिकों ने पुराने जंगलों को फिर से फिर से तैयार करने में निवेश की सलाह दी है।")["passed"])
        self.assertFalse(hlg.evaluate_hindi_script_quality("मुफ्त योजना में रोजाना टोकन और प्रति मिनट अनुरोधों की सीमा तय हैं जबकि बड़े पैमाने पर उपयोग के लिए पेड योजना है।")["passed"])

        # Original inputs must rewrite cleanly and idempotently
        b5 = hlg.validate_all_transformation_boundaries("जंगलों की पूर्ण पुनर्स्थापना से नदी का तेज बहाव चालीस प्रतिशत घट सकता है।")
        self.assertTrue(b5["passed"])
        self.assertTrue(b5["idempotent"])
        self.assertEqual(b5["representations"]["display_hi"], "जंगलों को पूरी तरह बहाल करने से नदी का तेज बहाव चालीस प्रतिशत घट सकता है।")

        b6 = hlg.validate_all_transformation_boundaries("वैज्ञानिकों ने पुराने जंगलों को फिर से पुनर्स्थापित करने में निवेश की सलाह दी है।")
        self.assertTrue(b6["passed"])
        self.assertTrue(b6["idempotent"])
        self.assertEqual(b6["representations"]["display_hi"], "वैज्ञानिकों ने पुराने जंगलों को बहाल करने में निवेश की सलाह दी है।")

    def test_02_multi_word_repetition_vs_legitimate_reduplication(self):
        self.assertTrue(hlg.evaluate_hindi_script_quality("बच्चे अलग-अलग रंगों से धीरे-धीरे सुंदर चित्र बना रहे हैं।")["passed"])
        self.assertTrue(hlg.evaluate_hindi_script_quality("सभी किसान अपने-अपने खेतों में समय पर सिंचाई का काम पूरा करते हैं।")["passed"])
        self.assertFalse(hlg.evaluate_hindi_script_quality("इसके लिए इसके लिए हमें नया खाता बनाना जरूरी होता है।")["passed"])
        self.assertFalse(hlg.evaluate_hindi_script_quality("मुफ्त योजना में मुफ्त योजना में रोजाना सीमा तय होती है।")["passed"])

    def test_03_critical_term_acoustic_coverage_catches_stage02_defects(self):
        self.assertIn("CRITICAL_TERM_CORRUPTED:जांच->जान", av.check_critical_term_coverage("आप व्हिस्पर मॉडल को जांच सकते हैं।", "आप विस्पर मॉडल को जान सकते हैं"))
        self.assertIn("CRITICAL_TERM_CORRUPTED:पेड->पेड़", av.check_critical_term_coverage("बड़े पैमाने पर उपयोग के लिए पेड योजना है।", "बड़े पैमाने पर उपयोग के लिए पेड़ योजना है"))
        self.assertIn("CRITICAL_TERM_CORRUPTED:वीगो->बीगो", av.check_critical_term_coverage("वीगो के अनुसार किराया बढ़ा है।", "बीगो के अनुसार किराया बढ़ा है"))
        groq_cov = av.check_critical_term_coverage("तेज एआई एपीआई सेवा और डेवलपर खाता जरूरी है।", "तेज सेवा और डेबल पर खाता जरूरी है")
        self.assertIn("CRITICAL_TERM_MISSING:एपीआई", groq_cov)
        self.assertIn("CRITICAL_TERM_CORRUPTED:डेवलपर->डेबल", groq_cov)

    def test_04_claim_level_semantic_validation_detects_qualifier_and_causation_drift(self):
        claims_air = [{"qualifier": "average", "causation": "", "value": "56", "evidence_ref": "average domestic one-way airfares rising about 56 per cent"}]
        bad_all = "लगभग सभी एयरलाइनों के टिकट छप्पन प्रतिशत महंगे हो गए हैं और बढ़ती मांग के कारण खर्च बढ़ा है।"
        res = hlg.validate_claim_semantics(bad_all, claims_air)
        self.assertFalse(res["passed"])
        self.assertIn("CLAIM_DISTORTION_AVERAGE_AS_ALL", res["issues"])
        self.assertIn("CLAIM_DISTORTION_UNSUPPORTED_CAUSATION", res["issues"])

        claims_rain = [{"qualifier": "up_to", "value": "40", "evidence_ref": "could reduce peak river flows by as much as 40%"}]
        bad_exact = "वर्षावन लगाने से नदी का बहाव निश्चित रूप से चालीस प्रतिशत घटेगा ही।"
        res2 = hlg.validate_claim_semantics(bad_exact, claims_rain)
        self.assertFalse(res2["passed"])

    def test_05_post_transformation_hashes_recorded_and_privacy_clean(self):
        b = hlg.validate_all_transformation_boundaries("मुफ्त योजना में रोजाना टोकन की सीमा तय है जबकि बड़े पैमाने पर उपयोग के लिए पेड योजना है।")
        self.assertTrue(b["passed"])
        self.assertEqual(len(b["boundaries"]), 5)
        self.assertTrue(all(len(st["sha256"]) == 16 for st in b["boundaries"]))
        p = subprocess.run(
            ["git", "ls-files", "reports/v3_stage021_final_hindi_quality/private_audio", "reports/v3_stage021_final_hindi_quality/private_videos", "*.wav", "*.mp4"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(p.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
