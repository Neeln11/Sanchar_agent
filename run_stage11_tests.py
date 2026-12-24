import json
import os
import subprocess
import unittest

import acoustic_validator as av
import contextual_bandit as cb_mod
import hindi_language_gate as hlg
import reward_engine as re_mod
import stage1_agents as s1


class TestStage11Hardening(unittest.TestCase):
    def test_01_preserves_original_stage1_owner_approval_untouched(self):
        rev_path = os.path.join("reports", "v3_stage11_final_validation", "OWNER_STAGE1_REVIEW_RESULT.json")
        self.assertTrue(os.path.exists(rev_path))
        rev = json.load(open(rev_path, encoding="utf-8"))
        eps = rev.get("episodes", {})
        self.assertEqual(len(eps), 6)
        self.assertEqual(sum(1 for v in eps.values() if v.get("decision") == "APPROVE"), 6)

    def test_02_title_question_coverage_and_scientific_editorial_gates(self):
        # Missing sunset/red explanation in blue sky script must fail
        r_inc = hlg.evaluate_hindi_script_quality(
            "नासा के अनुसार दिन में नीले रंग की तरंगें हवा के कणों से टकराकर चारों तरफ बिखर जाती हैं और आसमान नीला दिखता है।",
            title="दिन में आसमान नीला और सूर्यास्त के समय लाल क्यों दिखता है?",
        )
        self.assertFalse(r_inc["passed"])
        self.assertTrue(any("INCOMPLETE_TITLE_COVERAGE" in d for d in r_inc["defects"]))

        # Unsupported intentionality must fail
        r_int = hlg.evaluate_hindi_script_quality(
            "तैरते समय ऑक्टोपस जानबूझकर अपने दिल को रोक लेता है ताकि ऊर्जा बची रहे।",
            evidence_text="the systemic heart pauses when swimming",
        )
        self.assertFalse(r_int["passed"])
        self.assertIn("UNSUPPORTED_INTENTIONALITY", r_int["defects"])

        # Tendency overstated as universal rule must fail
        r_ten = hlg.evaluate_hindi_script_quality(
            "मनोविज्ञान में यह अटल नियम है कि अधूरे काम हमेशा याद रहते हैं और मानसिक दबाव बनाए रखता है।",
            evidence_text="the reported tendency to remember uncompleted tasks",
        )
        self.assertFalse(r_ten["passed"])

    def test_03_duration_30_60s_and_dynamic_evidence_critical_terms(self):
        self.assertFalse(hlg.validate_duration_30_60s(25.5)[0])
        self.assertFalse(hlg.validate_duration_30_60s(62.0)[0])
        self.assertTrue(hlg.validate_duration_30_60s(39.4)[0])

        # Dynamic evidence-derived critical terms catch missing instruments/mechanisms/बल्कि->बल्ले
        crit1 = av.check_critical_term_coverage(
            "वैज्ञानिकों ने पत्थरों पर उपग्रह संकेत और कैमरे लगाए।",
            "वैज्ञानिकों ने पत्थरों पर कैमरे लगाए",
        )
        self.assertIn("CRITICAL_TERM_MISSING:उपग्रह", crit1)
        crit2 = av.check_critical_term_coverage(
            "ऑक्टोपस के तीन दिल और गलफड़ों तक खून जाता है।",
            "ऑक्टोपस के तीन दिल और तक खून जाता है",
        )
        self.assertIn("CRITICAL_TERM_MISSING:गलफड़ों", crit2)
        crit3 = av.check_critical_term_coverage(
            "यह रंग अलग नहीं बल्कि एक समान होता है।",
            "यह रंग अलग नहीं बल्ले एक समान होता है",
        )
        self.assertIn("CRITICAL_TERM_CORRUPTED:बल्कि->बल्ले", crit3)

    def test_04_rl_canonical_taxonomy_exact_prob_and_reward_v11(self):
        self.assertEqual(cb_mod.canonicalize_hook_type("surprising_comparison"), "surprising_fact")
        self.assertEqual(cb_mod.canonicalize_hook_type("everyday_mystery"), "mystery_lead")
        lin = cb_mod.LinUCBContextualBandit(mode="SHADOW_MODE")
        ctx = {"category": "amazing_facts_science", "subtopic": "space", "evergreen_or_trending": "evergreen", "evidence_reliability": 0.95}
        arms = [{"action_id": a, "gates_passed": True} for a in cb_mod.CANONICAL_HOOK_TYPES]
        sel = lin.select_action(ctx, arms, seed=42)
        # All 5 arms initially tied -> exact probability = 1/5 = 0.2
        self.assertAlmostEqual(sel["action_probability"], 0.2, places=4)

        self.assertEqual(re_mod.REWARD_VERSION, "1.1.0")
        self.assertIn("UNAVAILABLE", re_mod.YOUTUBE_ANALYTICS_API_AVAILABILITY["viewed_vs_swiped"])

    def test_05_privacy_stage11_media_not_tracked_in_git(self):
        p = subprocess.run(
            ["git", "ls-files", "reports/v3_stage11_final_validation/private_audio", "reports/v3_stage11_final_validation/private_videos", "*.wav", "*.mp4"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(p.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
