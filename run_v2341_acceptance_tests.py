"""
V2.3.4.1 Comprehensive Automated Test Suite (Phase 12).
Tests Scheduling, Independent Execution, Shared State, Analytics Collection,
Publication Scoring, Statistical Peak-Time Discovery, and Security/Dry-Run Isolation.
"""

import copy
import datetime
import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import analytics_collector as ac
import publication_scorer as ps
import schedule_manager as sm

IST = ZoneInfo("Asia/Kolkata")
UTC = datetime.timezone.utc


class TestV2341Scheduling(unittest.TestCase):
    def test_01_load_default_schedule_and_windows(self):
        cfg = sm.load_schedule()
        self.assertEqual(cfg["timezone"], "Asia/Kolkata")
        self.assertEqual(len(cfg["slots"]), 4)
        self.assertEqual([s["publish_time_ist"] for s in cfg["slots"]], ["08:30", "13:00", "18:00", "21:00"])

    def test_02_ist_utc_day_and_month_boundary_conversion(self):
        # 00:30 IST on Jan 1, 2027 -> 19:00 UTC on Dec 31, 2026
        utc_iso, ist_iso = sm.ist_hhmm_to_utc_iso("2027-01-01", "00:30")
        self.assertEqual(utc_iso, "2026-12-31T19:00:00Z")
        self.assertTrue(ist_iso.startswith("2027-01-01T00:30:00+05:30"))

        # 08:30 IST -> 03:00 UTC same day
        utc_iso2, _ = sm.ist_hhmm_to_utc_iso("2026-12-10", "08:30")
        self.assertEqual(utc_iso2, "2026-12-10T03:00:00Z")

    def test_03_invalid_schedule_and_spacing_rejected(self):
        bad_tz = copy.deepcopy(sm.load_schedule())
        bad_tz["timezone"] = "UTC"
        with self.assertRaises(sm.ScheduleValidationError):
            sm.validate_schedule(bad_tz)

        bad_slot = copy.deepcopy(sm.load_schedule())
        bad_slot["slots"][0]["slot_id"] = "INVALID_SLOT"
        with self.assertRaises(sm.ScheduleValidationError):
            sm.validate_schedule(bad_slot)

        bad_spacing = copy.deepcopy(sm.load_schedule())
        bad_spacing["slots"][1]["trigger_time_ist"] = "09:00"
        bad_spacing["slots"][1]["publish_time_ist"] = "09:30"  # Only 60m after 08:30 (< 180m)
        with self.assertRaises(sm.ScheduleValidationError):
            sm.validate_schedule(bad_spacing)

    def test_04_weekday_weekend_overrides_and_dynamic_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "sched.json")
            base = sm.load_schedule()
            sm.atomic_write_json(p, base)
            updated = sm.apply_schedule_update(
                {
                    "schedule_version": "v2.3.4.1-test-2",
                    "weekend_overrides": {"FREE_AI_TOOL": {"trigger_time_ist": "21:00", "publish_time_ist": "21:30"}},
                },
                reason="unit test weekend shift",
                path=p,
            )
            self.assertEqual(updated["schedule_version"], "v2.3.4.1-test-2")
            sat = sm.get_effective_slots_for_date(updated, "2026-12-12")  # Saturday
            mon = sm.get_effective_slots_for_date(updated, "2026-12-14")  # Monday
            self.assertEqual(sat[3]["publish_time_ist"], "21:30")
            self.assertEqual(mon[3]["publish_time_ist"], "21:00")

            rolled = sm.rollback_schedule(path=p)
            self.assertEqual(rolled["schedule_version"], base["schedule_version"])
            self.assertEqual(rolled["weekend_overrides"], {})


class TestV2341SharedStateAndRecovery(unittest.TestCase):
    def test_05_idempotent_reservation_and_stale_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            sp = os.path.join(td, "slot_state.json")
            t0 = datetime.datetime(2026, 12, 10, 2, 30, tzinfo=UTC)
            ok1, msg1, eid1 = sm.acquire_slot_reservation("20261210", "INTL_TOP5", state_path=sp, dry_run=False, now_utc=t0)
            self.assertTrue(ok1)
            self.assertEqual(msg1, "RESERVED")

            # Concurrent duplicate trigger 5 minutes later must be blocked
            t1 = t0 + datetime.timedelta(minutes=5)
            ok2, msg2, _ = sm.acquire_slot_reservation("20261210", "INTL_TOP5", state_path=sp, dry_run=False, now_utc=t1)
            self.assertFalse(ok2)
            self.assertIn("Concurrent execution active", msg2)

            # Stale execution (> 45 min) can be recovered
            t2 = t0 + datetime.timedelta(minutes=50)
            ok3, _, eid3 = sm.acquire_slot_reservation("20261210", "INTL_TOP5", state_path=sp, dry_run=False, now_utc=t2)
            self.assertTrue(ok3)

            # Finalized UPLOADED slot is permanently idempotent
            sm.update_slot_reservation("20261210", "INTL_TOP5", eid3, "UPLOADED", detail="vid123", state_path=sp, dry_run=False)
            ok4, msg4, _ = sm.acquire_slot_reservation("20261210", "INTL_TOP5", state_path=sp, dry_run=False, now_utc=t2 + datetime.timedelta(minutes=5))
            self.assertFalse(ok4)
            self.assertIn("UPLOADED", msg4)

    def test_06_dry_run_isolation_and_missed_deadline_policy(self):
        with tempfile.TemporaryDirectory() as td:
            sp = os.path.join(td, "slot_state.json")
            ok, msg, _ = sm.acquire_slot_reservation("20261210", "INTL_TOP5", state_path=sp, dry_run=True)
            self.assertTrue(ok)
            self.assertEqual(msg, "DRY_RUN_READ_ONLY")
            self.assertFalse(os.path.exists(sp))

        cfg = sm.load_schedule()
        # 08:20 IST for 08:30 publish -> scheduled
        p1 = sm.resolve_slot_publish_policy("INTL_TOP5", cfg, now_ist=datetime.datetime(2026, 12, 10, 8, 20, tzinfo=IST), target_date_ist="2026-12-10")
        self.assertEqual(p1["mode"], "scheduled")
        self.assertEqual(p1["publish_at_utc"], "2026-12-10T03:00:00Z")

        # 08:40 IST (10m late <= 20m grace, 4h20m before 13:00) -> late_immediate
        p2 = sm.resolve_slot_publish_policy("INTL_TOP5", cfg, now_ist=datetime.datetime(2026, 12, 10, 8, 40, tzinfo=IST), target_date_ist="2026-12-10")
        self.assertEqual(p2["mode"], "late_immediate")

        # 09:05 IST (35m late > 20m grace) -> SKIPPED_MISSED_WINDOW
        p3 = sm.resolve_slot_publish_policy("INTL_TOP5", cfg, now_ist=datetime.datetime(2026, 12, 10, 9, 5, tzinfo=IST), target_date_ist="2026-12-10")
        self.assertEqual(p3["mode"], "SKIPPED_MISSED_WINDOW")

    def test_07_periodic_dispatcher_and_emergency_pause(self):
        with tempfile.TemporaryDirectory() as td:
            sp = os.path.join(td, "slot_state.json")
            cfg = sm.load_schedule()
            due = sm.check_due_slots(cfg, now_ist=datetime.datetime(2026, 12, 10, 8, 5, tzinfo=IST), state_path=sp)
            self.assertEqual([s["slot_id"] for s in due], ["INTL_TOP5"])

            paused_cfg = copy.deepcopy(cfg)
            paused_cfg["paused"] = True
            self.assertEqual(sm.check_due_slots(paused_cfg, now_ist=datetime.datetime(2026, 12, 10, 8, 5, tzinfo=IST), state_path=sp), [])


class TestV2341AnalyticsAndPeakTimeEngine(unittest.TestCase):
    def test_08_observation_window_classification_and_missing_metrics(self):
        self.assertEqual(ac.classify_observation_window(0.5), "pre_window")
        self.assertEqual(ac.classify_observation_window(1.2), "1h")
        self.assertEqual(ac.classify_observation_window(6.5), "6h")
        self.assertEqual(ac.classify_observation_window(25.0), "24h")
        self.assertEqual(ac.classify_observation_window(75.0), "72h")
        self.assertEqual(ac.classify_observation_window(170.0), "7d")
        self.assertEqual(ac.classify_observation_window(300.0), "mature_archive")

        # Missing metrics stay None, tiny views don't inflate engagement rate
        scored = ps.score_publication_cohort([
            {"video_id": "tiny", "analytics_views": 2, "likes": 2, "avg_percentage_viewed": None},
            {"video_id": "real", "analytics_views": 100, "engaged_views": 40, "avg_percentage_viewed": 70.0, "likes": 8, "comments": 2, "subscribers_gained": 2, "shares": 1},
        ])
        self.assertEqual(scored[0]["confidence"], "LOW")
        self.assertIn("audience_retention", scored[0]["missing_metrics"])
        self.assertGreater(scored[1]["publication_performance_score"], scored[0]["publication_performance_score"])

    def test_09_synthetic_known_peak_vs_confounded_vs_insufficient(self):
        # Synthetic known-peak dataset (explicitly synthetic for unit test)
        synth_peak = []
        cats = ["INTL_TOP5", "INDIA_TOP5_1", "INDIA_TOP5_2", "FREE_AI_TOOL"]
        for i in range(12):
            synth_peak.append({
                "video_id": f"syn_21_{i}", "category": cats[i % 4], "published_hour_ist": 21,
                "published_day_ist": "Monday" if i < 8 else "Saturday",
                "analytics_views": 500, "engaged_views": 250, "avg_percentage_viewed": 85.0,
                "likes": 40, "comments": 10, "subscribers_gained": 8, "shares": 5,
            })
            synth_peak.append({
                "video_id": f"syn_08_{i}", "category": cats[i % 4], "published_hour_ist": 8,
                "published_day_ist": "Monday" if i < 8 else "Saturday",
                "analytics_views": 120, "engaged_views": 20, "avg_percentage_viewed": 35.0,
                "likes": 2, "comments": 0, "subscribers_gained": 0, "shares": 0,
            })
        res_peak = ps.discover_peak_times(synth_peak, min_samples_per_window=10)
        self.assertEqual(res_peak["evidence_classification"], "OBSERVED_HISTORICAL_PERFORMANCE")
        self.assertTrue(res_peak["safe_to_adapt_schedule"])
        self.assertEqual(res_peak["recommended_hours_ist"][0], 21)

        # Category-confounded dataset: 21:00 only has FREE_AI_TOOL, 08:00 only has INTL_TOP5 -> blocked!
        confounded = []
        for i in range(12):
            confounded.append({
                "video_id": f"c21_{i}", "category": "FREE_AI_TOOL", "published_hour_ist": 21,
                "published_day_ist": "Tuesday", "analytics_views": 400, "engaged_views": 200, "avg_percentage_viewed": 80.0,
            })
            confounded.append({
                "video_id": f"c08_{i}", "category": "INTL_TOP5", "published_hour_ist": 8,
                "published_day_ist": "Tuesday", "analytics_views": 100, "engaged_views": 20, "avg_percentage_viewed": 40.0,
            })
        res_conf = ps.discover_peak_times(confounded, min_samples_per_window=10)
        self.assertEqual(res_conf["evidence_classification"], "INSUFFICIENT_EVIDENCE")
        self.assertFalse(res_conf["safe_to_adapt_schedule"])

        # Insufficient sample rejection (n=3)
        res_small = ps.discover_peak_times(synth_peak[:6], min_samples_per_window=10)
        self.assertEqual(res_small["evidence_classification"], "INSUFFICIENT_EVIDENCE")
        self.assertFalse(res_small["safe_to_adapt_schedule"])

    def test_10_30_day_experiment_phases(self):
        self.assertEqual(ps.get_experiment_phase("2026-12-10", "2026-12-12")["phase"], "DAYS_1_7_BASELINE")
        self.assertEqual(ps.get_experiment_phase("2026-12-10", "2026-12-18")["phase"], "DAYS_8_14_CONTROLLED_EXPLORATION")
        self.assertEqual(ps.get_experiment_phase("2026-12-10", "2026-12-28")["phase"], "DAYS_15_30_EVALUATION")
        self.assertEqual(ps.get_experiment_phase("2026-12-10", "2027-01-12")["phase"], "DAY_31_PLUS_ADAPTIVE")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
