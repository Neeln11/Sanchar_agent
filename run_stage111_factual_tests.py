"""
Stage 1.1.1 Phase 5: Targeted Factual & Acoustic Regression Tests.
Covers all newly discovered real-world production failure classes:
- Impossible Earth/universe chronology (125 billion years ago)
- Chemical signature hallucinated as physical smell
- Conditional survival overstated as easy/guaranteed
- Study-population overgeneralization
- Uncertainty overclaim (पक्के सबूत, पूरी तरह सक्षम)
- Context-safe nukta normalization (तेज़ <-> तेज)
- Genuine missing critical word still rejected
- Missing negation & missing scientific condition still rejected
- Preserves raw text & raw transcript untouched
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import acoustic_validator as av
import hindi_language_gate as hlg


class TestStage111FactualAndAcousticGuards(unittest.TestCase):
    def test_01_impossible_chronology_125_billion_years_caught(self):
        res = hlg.check_scientific_and_editorial_quality(
            "वैज्ञानिक मानते हैं कि ये घटनाएँ सौ पच्चीस अरब वर्ष पूर्व हुई होंगी।",
            evidence_text="Physicists discovered thin carbon-based layers may have helped start life on Earth.",
        )
        self.assertFalse(res["passed"])
        self.assertIn("IMPOSSIBLE_CHRONOLOGY_OVER_UNIVERSE_AGE", res["issues"])

    def test_02_valid_540_million_years_not_flagged_chronology(self):
        res = hlg.check_scientific_and_editorial_quality(
            "लगभग चौवन करोड़ वर्ष पुराने विकास क्रम के साक्ष्य मिले हैं।",
            evidence_text="Evolution stretching back 540 million years.",
        )
        self.assertTrue(res["passed"])

    def test_03_chemical_signature_as_smell_caught(self):
        res = hlg.check_scientific_and_editorial_quality(
            "एपोलो सत्रह के नमूनों में एक अजीब गंध मिली जो पृथ्वी से अलग है।",
            evidence_text="Scientists analyzing Apollo 17 samples discovered a mysterious sulfur signature unlike anything on Earth.",
        )
        self.assertFalse(res["passed"])
        self.assertIn("CHEMICAL_SIGNATURE_AS_SMELL_HALLUCINATION", res["issues"])

    def test_04_actual_smell_in_evidence_allowed(self):
        res = hlg.check_scientific_and_editorial_quality(
            "प्रयोग में एक अजीब गंध मिली।",
            evidence_text="The chemical emitted a strange odor during testing.",
        )
        self.assertTrue(res["passed"])

    def test_05_conditional_survival_overstated_caught(self):
        res = hlg.check_scientific_and_editorial_quality(
            "ये जीव मंगल ग्रह की सतह पर एक हजार से अधिक वर्षों तक आसानी से जीवित रह सकते हैं।",
            evidence_text="Tardigrades could survive on Mars for more than 1,000 years if properly shielded from UV radiation while dormant.",
        )
        self.assertFalse(res["passed"])
        self.assertIn("CONDITIONAL_SURVIVAL_OVERSTATED", res["issues"])

    def test_06_study_population_overgeneralization_caught(self):
        res = hlg.check_scientific_and_editorial_quality(
            "यह तकनीक दुनिया भर के सभी लोगों की सोच तुरंत बदल देती है।",
            evidence_text="A five-minute conversation convinced nearly one in three participants.",
        )
        self.assertFalse(res["passed"])
        self.assertIn("STUDY_POPULATION_OVERGENERALIZED", res["issues"])

    def test_07_pakke_saboot_and_poori_tarah_saksham_caught(self):
        r1 = hlg.check_scientific_and_editorial_quality(
            "यह खोज प्राचीन वायुमंडल के पक्के सबूत प्रदान कर सकती है।",
            evidence_text="It could reveal evidence of the Moon's ancient atmosphere.",
        )
        r2 = hlg.check_scientific_and_editorial_quality(
            "कृत्रिम बुद्धिमत्ता लोगों को मनाने में पूरी तरह सक्षम हो सकती है।",
            evidence_text="A chatbot may help shift beliefs in a five-minute conversation.",
        )
        self.assertIn("UNSUPPORTED_SCIENTIFIC_CERTAINTY_OVERCLAIM", r1["issues"])
        self.assertIn("UNSUPPORTED_SCIENTIFIC_CERTAINTY_OVERCLAIM", r2["issues"])

    def test_08_nukta_normalization_tez_matches_tez(self):
        m = av.compute_narration_metrics("जटिल अणु बनना तेज़ हो जाता था।", "जटिल अणु बनना तेज हो जाता था।")
        self.assertEqual(m["similarity"], 1.0)
        self.assertEqual(m["wer"], 0.0)

    def test_09_genuine_missing_critical_word_still_rejected(self):
        cr = av.check_critical_term_coverage("प्राचीन रोमन स्क्रॉल की स्याही में सीसा था।", "प्राचीन रोमन स्क्रॉल की में सीसा था।")
        self.assertTrue(len(cr) > 0)

    def test_10_missing_title_negation_still_caught(self):
        res = hlg.check_title_question_coverage("बिना सुरक्षा के जीव मंगल पर क्यों नहीं बचते?", "मंगल ग्रह पर जीव रह सकते हैं।")
        self.assertFalse(res["passed"])
        self.assertIn("MISSING_TITLE_NEGATION", res["material_flags"])

    def test_11_raw_text_unmutated_by_nukta_helper(self):
        orig = "तेज़ गति से चलना।"
        norm = av._normalize_for_narration_compare(orig)
        self.assertIn("ज़", orig)
        self.assertNotIn("ज़", norm)

    def test_12_topic_identity_media_sha_populator(self):
        import topic_identity as ti
        ident = ti.build_topic_identity("ep1", "t1", "https://example.com/a", "ev")
        self.assertIsNone(ident["media_sha256"])
        ident2 = ti.build_topic_identity("ep1", "t1", "https://example.com/a", "ev", media_path=__file__)
        self.assertEqual(len(ident2["media_sha256"]), 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
