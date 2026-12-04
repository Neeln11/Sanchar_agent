import copy
import datetime
import json
import os
import subprocess
import tempfile
import cv2
import numpy as np
from quality_gate import FFMPEG, evaluate_video_quality

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VALID_MP4 = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261204_01_INTL_TOP5.mp4")
VALID_SRT = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", "DAILY_20261204_01_INTL_TOP5.srt")
VALID_SPEC_PATH = os.path.join(BASE_DIR, "Viral_Clips", "Metadata", "v2_episode_1.json")

def make_synthetic_mp4(path, w=1080, h=1920, black=False, frozen=False, no_audio=False, clipped=False):
    tmp_vid = path + "_v.mp4"
    out = cv2.VideoWriter(tmp_vid, cv2.VideoWriter_fourcc(*"mp4v"), 30, (w, h))
    for f in range(30 * 16):
        if black:
            fr = np.zeros((h, w, 3), dtype=np.uint8)
        elif frozen:
            fr = np.full((h, w, 3), 120, dtype=np.uint8)
            cv2.rectangle(fr, (100, 100), (400, 400), (250, 200, 20), -1)
        else:
            fr = np.zeros((h, w, 3), dtype=np.uint8)
            cv2.circle(fr, (200 + (f * 2) % 600, 500), 80, (250, 200, 20), -1)
        out.write(fr)
    out.release()
    if no_audio:
        subprocess.run([FFMPEG, "-y", "-i", tmp_vid, "-c:v", "libx264", "-x264-params", "nal-hrd=cbr", "-b:v", "400k", "-minrate", "400k", "-maxrate", "400k", "-bufsize", "400k", "-pix_fmt", "yuv420p", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        amp = "0.99" if clipped else "0.2"
        subprocess.run([FFMPEG, "-y", "-i", tmp_vid, "-f", "lavfi", "-i", f"sine=frequency=440:duration=16,volume={amp}", "-c:v", "libx264", "-x264-params", "nal-hrd=cbr", "-b:v", "400k", "-minrate", "400k", "-maxrate", "400k", "-bufsize", "400k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(tmp_vid):
        os.remove(tmp_vid)

def run_all_tests():
    with open(VALID_SPEC_PATH, "r", encoding="utf-8") as f:
        base_spec = json.load(f)
    base_spec["claim_verifications"] = [{
        "claim": "Test verified claim",
        "source_url": "https://www.bbc.co.uk/news",
        "source_name": "bbc.co.uk",
        "pub_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "verified_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "supporting_evidence": "Verified summary",
        "status": "CORROBORATED",
        "numerical_values": [],
    }]
    base_spec["story_titles_raw"] = ["Unique valid story title for test"]

    tmpdir = tempfile.mkdtemp(prefix="v21_neg_")
    results = []

    def check_case(name, spec_mod, mp4=VALID_MP4, srt=VALID_SRT, used=None, up_state=None):
        rep = evaluate_video_quality(spec_mod, mp4, srt, threshold=85, used_set=used, upload_state=up_state)
        results.append({
            "test": name,
            "expected_passed": False,
            "actual_passed": rep["passed"],
            "score": rep["score"],
            "critical_failures": rep["critical_failures"],
            "test_ok": (rep["passed"] is False),
        })

    # 1. Incomplete headline
    s = copy.deepcopy(base_spec)
    s["phrases"][0]["en"] = "Astronomers discover a triple-star system that should"
    check_case("01_incomplete_headline", s)

    # 2. Unsupported statistic
    s = copy.deepcopy(base_spec)
    s["scenes"][0] = {"type": "CANDLE_TREND", "pill": "MARKET", "heading": "STOCK SURGE"}
    check_case("02_unsupported_statistic", s)

    # 3. Missing source
    s = copy.deepcopy(base_spec)
    s["source_urls"] = []
    check_case("03_missing_source", s)

    # 4. Outdated news (>72h)
    s = copy.deepcopy(base_spec)
    s["claim_verifications"][0]["pub_timestamp"] = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=5)).isoformat()
    check_case("04_outdated_news", s)

    # 5. Duplicate story
    s = copy.deepcopy(base_spec)
    check_case("05_duplicate_story", s, used={"Unique valid story title for test"})

    # 6. Misleading hook
    s = copy.deepcopy(base_spec)
    s["misleading_hook"] = True
    check_case("06_misleading_hook", s)

    # 7. Caption overflow (>9 words / wide single line)
    srt_ov = os.path.join(tmpdir, "ov.srt")
    with open(srt_ov, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:03,000\nThis is an excessively wide single line caption with far too many words for Shorts\n")
    check_case("07_caption_overflow", copy.deepcopy(base_spec), srt=srt_ov)

    # 8. Excessively long subtitle cue (>5.5s)
    srt_long = os.path.join(tmpdir, "long.srt")
    with open(srt_long, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:08,500\nShort cue text\n")
    check_case("08_excessively_long_cue", copy.deepcopy(base_spec), srt=srt_long)

    # 9. Overlapping subtitle timestamps
    srt_ol = os.path.join(tmpdir, "ol.srt")
    with open(srt_ol, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:04,000\nFirst caption segment\n\n2\n00:00:03,000 --> 00:00:06,000\nOverlapping second segment\n")
    check_case("09_overlapping_timestamps", copy.deepcopy(base_spec), srt=srt_ol)

    # 10. Incorrect video resolution
    mp4_res = os.path.join(tmpdir, "bad_res.mp4")
    make_synthetic_mp4(mp4_res, w=640, h=480)
    check_case("10_incorrect_resolution", copy.deepcopy(base_spec), mp4=mp4_res)

    # 11. Missing audio
    mp4_noaud = os.path.join(tmpdir, "no_aud.mp4")
    make_synthetic_mp4(mp4_noaud, no_audio=True)
    check_case("11_missing_audio", copy.deepcopy(base_spec), mp4=mp4_noaud)

    # 12. Black frames
    mp4_blk = os.path.join(tmpdir, "black.mp4")
    make_synthetic_mp4(mp4_blk, black=True)
    check_case("12_black_frames", copy.deepcopy(base_spec), mp4=mp4_blk)

    # 13. Frozen video
    mp4_frz = os.path.join(tmpdir, "frozen.mp4")
    make_synthetic_mp4(mp4_frz, frozen=True)
    check_case("13_frozen_video", copy.deepcopy(base_spec), mp4=mp4_frz)

    # 14. Audio clipping
    mp4_clip = os.path.join(tmpdir, "clip.mp4")
    make_synthetic_mp4(mp4_clip, clipped=True)
    check_case("14_audio_clipping", copy.deepcopy(base_spec), mp4=mp4_clip)

    # 15. Incorrect free-plan claim
    s = copy.deepcopy(base_spec)
    s["id"] = "DAILY_20261204_04_FREE_AI_TOOL"
    s["claim_verifications"][0]["free_plan_verified"] = False
    check_case("15_incorrect_free_plan_claim", s)

    # 16. Duplicate upload attempt
    s = copy.deepcopy(base_spec)
    check_case("16_duplicate_upload_attempt", s, up_state={s["id"]: {"status": "UPLOADED", "video_id": "abc123"}})

    passed_n = sum(1 for r in results if r["test_ok"])
    out_obj = {"total": len(results), "passed": passed_n, "failed": len(results) - passed_n, "results": results}
    with open(os.path.join(BASE_DIR, "negative_test_results.json"), "w", encoding="utf-8") as f:
        json.dump(out_obj, f, indent=2)
    print(f"NEGATIVE_TESTS: {passed_n}/{len(results)} rejected defective content as expected.")

if __name__ == "__main__":
    run_all_tests()
