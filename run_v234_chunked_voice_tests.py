"""Tests for chunked Base64 cloud reference voice reconstruction and fail-closed checks."""

import base64
import json
import os
import tempfile
import unittest

import reconstruct_reference_voice as rrv

WAV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "reference_voice_hi.wav")


def _build_valid_env():
    raw = open(WAV_PATH, "rb").read()
    b64 = base64.b64encode(raw).decode("ascii")
    env = {
        "TFE_REFERENCE_VOICE_TEXT": "नमस्कार आज हम भारत की बड़ी खबरों पर नजर डालेंगे",
        "TFE_REFERENCE_VOICE_LICENSED": "1",
    }
    chunk_size = 45000
    for i in range(6):
        env[f"TFE_REFERENCE_VOICE_B64_{i + 1:02d}"] = b64[i * chunk_size : (i + 1) * chunk_size]
    return env


class TestChunkedVoiceReconstruction(unittest.TestCase):
    def test_01_valid_6_chunk_reconstruction(self):
        env = _build_valid_env()
        out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        try:
            info = rrv.reconstruct_from_env(out, env=env)
            self.assertEqual(info["bytes"], 188204)
            self.assertEqual(info["sha256"], rrv.EXPECTED_SHA256)
            self.assertEqual(info["sample_rate"], 24000)
            self.assertEqual(info["channels"], 1)
            self.assertTrue(os.path.exists(out))
        finally:
            if os.path.exists(out):
                os.remove(out)

    def test_02_missing_chunk_fails_closed(self):
        env = _build_valid_env()
        del env["TFE_REFERENCE_VOICE_B64_03"]
        out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        with self.assertRaises(ValueError):
            rrv.reconstruct_from_env(out, env=env)

    def test_03_reordered_chunks_fail_closed(self):
        env = _build_valid_env()
        env["TFE_REFERENCE_VOICE_B64_02"], env["TFE_REFERENCE_VOICE_B64_03"] = (
            env["TFE_REFERENCE_VOICE_B64_03"],
            env["TFE_REFERENCE_VOICE_B64_02"],
        )
        out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        with self.assertRaises(ValueError):
            rrv.reconstruct_from_env(out, env=env)

    def test_04_corrupted_chunk_fails_closed(self):
        env = _build_valid_env()
        env["TFE_REFERENCE_VOICE_B64_04"] = "!!!" + env["TFE_REFERENCE_VOICE_B64_04"][3:]
        out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        with self.assertRaises(ValueError):
            rrv.reconstruct_from_env(out, env=env)

    def test_05_incorrect_expected_hash_fails_closed(self):
        env = _build_valid_env()
        out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        with self.assertRaises(ValueError):
            rrv.reconstruct_from_env(out, expected_sha256="0" * 64, env=env)

    def test_06_missing_authorization_or_transcript_fails_closed(self):
        env = _build_valid_env()
        env["TFE_REFERENCE_VOICE_LICENSED"] = "0"
        out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        with self.assertRaises(PermissionError):
            rrv.reconstruct_from_env(out, env=env)

        env2 = _build_valid_env()
        env2["TFE_REFERENCE_VOICE_TEXT"] = ""
        with self.assertRaises(ValueError):
            rrv.reconstruct_from_env(out, env=env2)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestChunkedVoiceReconstruction)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    out_json = {
        "total": res.testsRun,
        "passed": res.testsRun - len(res.failures) - len(res.errors),
        "failed": len(res.failures) + len(res.errors),
        "expected_sha256": rrv.EXPECTED_SHA256,
        "chunk_count": rrv.EXPECTED_CHUNKS,
    }
    with open("D:/GTA 6/reports/v234_final_integration/REFERENCE_VOICE_CHUNK_VALIDATION.json", "w", encoding="utf-8") as f:
        json.dump(out_json, f, indent=2)
    raise SystemExit(0 if res.wasSuccessful() else 1)
