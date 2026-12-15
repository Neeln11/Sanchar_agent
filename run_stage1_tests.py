import json
import os
import subprocess
import tempfile
import unittest

import contextual_bandit as cb_mod
import hindi_language_gate as hlg
import reward_engine as re_mod
import rl_data_store as rlds
import stage1_agents as s1


class TestStage1RLArchitecture(unittest.TestCase):
    def test_01_decision_record_blocks_future_analytics_leakage(self):
        bad_rec = {
            "episode_id": "ep_leak",
            "policy_version": "v1",
            "policy_mode": "SHADOW_MODE",
            "selection_policy": "linucb",
            "exploration_status": "EXPLORE",
            "action_probability": 0.5,
            "decision_timestamp_utc": "2026-12-15T00:00:00Z",
            "context_features": {
                "category": "amazing_facts_science",
                "evergreen_or_trending": "evergreen",
                "evidence_reliability": 0.9,
                "pub_window_ist": "18:00",
                "views": 1200,  # FORBIDDEN FUTURE METRIC
            },
            "selected_actions": {"hook_type": "curiosity"},
            "eligible_alternatives": ["curiosity"],
            "content_hash": "abc",
            "execution_hash": "def",
            "model_version": "indicf5",
            "prompt_version": "v1",
        }
        ok, issues = rlds.validate_decision_record(bad_rec)
        self.assertFalse(ok)
        self.assertIn("FUTURE_DATA_LEAKAGE:views", issues)

    def test_02_reward_engine_unpublished_pending_and_missing_not_zero(self):
        pend = re_mod.compute_reward({"views": 0}, published=False, is_synthetic=False)
        self.assertEqual(pend["status"], "PENDING")
        self.assertIsNone(pend["computed_reward"])
        self.assertEqual(pend["reward_completeness"], 0.0)

        partial = re_mod.compute_reward(
            {"audience_retention": 80.0, "viewed_vs_swiped": 75.0},
            published=True,
            snapshot_age_hours=24,
        )
        self.assertEqual(partial["status"], "PARTIAL")
        self.assertGreater(partial["computed_reward"], 0.7)
        self.assertIn("engaged_views_rate", partial["missing_metrics"])

    def test_03_hard_quality_gate_blocks_bandit_selection(self):
        lin = cb_mod.LinUCBContextualBandit(mode="SHADOW_MODE")
        ctx = {"category": "amazing_facts_science", "subtopic": "space", "evergreen_or_trending": "evergreen", "evidence_reliability": 0.95}
        with self.assertRaises(ValueError):
            lin.select_action(ctx, [{"action_id": "bad_clickbait", "gates_passed": False}])

    def test_04_bandit_duplicate_reward_prevention_and_persistence_rollback(self):
        lin = cb_mod.LinUCBContextualBandit(version="linucb_v1.0.0", mode="SIMULATION_MODE")
        ctx = {"category": "psychology_mysteries", "subtopic": "optical", "evergreen_or_trending": "evergreen", "evidence_reliability": 0.95}
        self.assertTrue(lin.update("ep_1", "arm_a", ctx, 0.8))
        self.assertFalse(lin.update("ep_1", "arm_a", ctx, 0.9))
        self.assertFalse(lin.update("ep_2", "arm_a", ctx, None))
        with tempfile.TemporaryDirectory() as td:
            p = lin.save(os.path.join(td, "v1.json"))
            restored = cb_mod.LinUCBContextualBandit.load(p)
            self.assertEqual(restored.version, "linucb_v1.0.0")
            self.assertIn("ep_1", restored.rewarded_episodes)

    def test_05_activation_readiness_blocks_insufficient_or_unapproved(self):
        res = cb_mod.check_learning_activation_readiness(
            outcomes=[{"status": "COMPLETE", "snapshot_age_hours": 72}] * 10,
            action_counts={"a": 5, "b": 5},
            baseline_ci_high=0.6,
            bandit_ci_low=0.58,
            owner_approved=False,
        )
        self.assertFalse(res["ready_for_live_activation"])
        self.assertTrue(len(res["blockers"]) >= 3)

    def test_06_topic_dedup_and_fv04_verb_fix(self):
        ok, _ = s1.check_semantic_originality(
            {"subject_key": "venus_rot", "angle_key": "day_year", "topic_summary": "Venus rotates backwards slowly"},
            [{"subject_key": "venus_rot", "angle_key": "day_year", "topic_summary": "Venus rotates backwards slowly"}],
        )
        self.assertFalse(ok)
        self.assertTrue(hlg.evaluate_hindi_script_quality("समुद्री किनारों की सफाई के लिए स्थानीय युवाओं ने रविवार को विशेष अभियान चलाया।")["passed"])

    def test_07_privacy_stage1_media_excluded_from_git(self):
        p = subprocess.run(
            ["git", "ls-files", "reports/v3_stage1_universal_hindi_shorts/private_audio", "reports/v3_stage1_universal_hindi_shorts/private_videos", "*.wav", "*.mp4"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(p.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
