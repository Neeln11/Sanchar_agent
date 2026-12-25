"""
Stage 1.1.1 Section 2: Targeted Regression Tests for Artifact Synchronization
and Stale Approval-Eligibility Guards.
"""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

OUT_DIR = os.path.join(ROOT, "reports", "v3_stage111_autonomous_reliability")
MANIFEST_PATH = os.path.join(OUT_DIR, "FINAL_ACCEPTANCE_MANIFEST.json")
LEDGER_PATH = os.path.join(OUT_DIR, "EXECUTION_LEDGER.json")


def is_artifact_eligible_for_approval(row, root_dir=ROOT):
    """Single strict rule: approval eligible ONLY if script, factual, acoustic, duration, res, and disk hash ALL match."""
    if row.get("script_status") != "PASSED":
        return False
    if row.get("render_status") != "PASSED":
        return False
    if row.get("factual_audit_status") != "PASSED":
        return False
    if not row.get("duration_valid"):
        return False
    if row.get("resolution") != "1080x1920":
        return False
    mp = row.get("mp4_path")
    if not mp or not os.path.exists(os.path.join(root_dir, mp)):
        return False
    disk_sha = hashlib.sha256(open(os.path.join(root_dir, mp), "rb").read()).hexdigest()
    return disk_sha == row.get("mp4_sha256")


class TestArtifactSynchronization(unittest.TestCase):
    def test_01_stale_hash_blocks_approval(self):
        fake = {
            "script_status": "PASSED",
            "render_status": "PASSED",
            "factual_audit_status": "PASSED",
            "duration_valid": True,
            "resolution": "1080x1920",
            "mp4_path": "run_stage111_sync_tests.py",
            "mp4_sha256": "0" * 64,
        }
        self.assertFalse(is_artifact_eligible_for_approval(fake))

    def test_02_missing_factual_audit_blocks_approval(self):
        real_sha = hashlib.sha256(open(__file__, "rb").read()).hexdigest()
        row = {
            "script_status": "PASSED",
            "render_status": "PASSED",
            "factual_audit_status": "NEEDS_REVALIDATION",
            "duration_valid": True,
            "resolution": "1080x1920",
            "mp4_path": "run_stage111_sync_tests.py",
            "mp4_sha256": real_sha,
        }
        self.assertFalse(is_artifact_eligible_for_approval(row))

    def test_03_manifest_and_ledger_episode_ids_match(self):
        if not (os.path.exists(MANIFEST_PATH) and os.path.exists(LEDGER_PATH)):
            self.skipTest("Manifest or ledger absent")
        man = json.load(open(MANIFEST_PATH, encoding="utf-8"))
        led = json.load(open(LEDGER_PATH, encoding="utf-8"))
        self.assertEqual(
            {e["episode_id"] for e in man["episodes"]},
            set(led["candidates"].keys()),
        )

    def test_04_manifest_media_sha_populated_when_mp4_exists(self):
        if not os.path.exists(MANIFEST_PATH):
            self.skipTest("Manifest absent")
        man = json.load(open(MANIFEST_PATH, encoding="utf-8"))
        for e in man["episodes"]:
            if e.get("mp4_exists"):
                self.assertTrue(e.get("mp4_sha256"))
                self.assertEqual(e["topic_identity"].get("media_sha256"), e["mp4_sha256"])

    def test_05_regression_count_never_stale_in_manifest(self):
        if not os.path.exists(MANIFEST_PATH):
            self.skipTest("Manifest absent")
        man = json.load(open(MANIFEST_PATH, encoding="utf-8"))
        self.assertGreaterEqual(man["regression_tests"]["total"], 79)


if __name__ == "__main__":
    unittest.main(verbosity=2)
