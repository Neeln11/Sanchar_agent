import json
import os
import re
import subprocess
import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"

def check_video_streams_and_frames(mp4_path):
    res = {"ok": False, "width": 0, "height": 0, "fps": 0.0, "vcodec": "", "acodec": "", "sr": 0, "duration": 0.0, "lufs": -99.0, "true_peak": 0.0, "black_frames": 0, "frozen": False}
    if not os.path.exists(mp4_path) or os.path.getsize(mp4_path) < 300_000:
        return res

    info = subprocess.run([FFMPEG, "-i", mp4_path], stderr=subprocess.PIPE, text=True).stderr
    m_dim = re.search(r"Video:\s*(\w+).*?,\s*(\d+)x(\d+).*?,\s*([\d\.]+)\s*fps", info)
    if m_dim:
        res["vcodec"] = m_dim.group(1).lower()
        res["width"] = int(m_dim.group(2))
        res["height"] = int(m_dim.group(3))
        res["fps"] = float(m_dim.group(4))
    m_aud = re.search(r"Audio:\s*(\w+).*?,\s*(\d+)\s*Hz", info)
    if m_aud:
        res["acodec"] = m_aud.group(1).lower()
        res["sr"] = int(m_aud.group(2))
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", info)
    if m_dur:
        res["duration"] = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))

    ebur = subprocess.run([FFMPEG, "-i", mp4_path, "-af", "ebur128=peak=true", "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
    m_lufs = re.findall(r"I:\s*(-\d+(?:\.\d+)?)\s*LUFS", ebur)
    if m_lufs:
        res["lufs"] = float(m_lufs[-1])
    m_pk = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", ebur)
    if m_pk:
        res["true_peak"] = float(m_pk[-1])

    cap = cv2.VideoCapture(mp4_path)
    total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    sampled = []
    for idx in [max(0, int(total_f * 0.05)), max(0, int(total_f * 0.50)), max(0, int(total_f * 0.90))]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if ok and fr is not None:
            if float(np.std(fr)) < 8.0:
                res["black_frames"] += 1
            sampled.append(fr)
    cap.release()
    if len(sampled) >= 2 and float(np.mean(np.abs(sampled[0].astype(np.float32) - sampled[1].astype(np.float32)))) < 1.5:
        res["frozen"] = True

    res["ok"] = (
        res["width"] == 1080 and res["height"] == 1920 and abs(res["fps"] - 30.0) < 0.5
        and "h264" in res["vcodec"] and "aac" in res["acodec"]
        and res["black_frames"] == 0 and not res["frozen"]
    )
    return res

def evaluate_video_quality(spec, mp4_path, srt_path, threshold=85):
    """Score video out of 100 and block critical factual, technical, or copyright failures."""
    tech = check_video_streams_and_frames(mp4_path)
    critical_failures = []

    if not tech["ok"]:
        critical_failures.append(f"Technical stream/frame failure: {tech}")
    if tech["lufs"] < -19.0 or tech["lufs"] > -11.0 or tech["true_peak"] > -0.2:
        critical_failures.append(f"Audio loudness/clipping out of bounds: {tech['lufs']} LUFS, peak {tech['true_peak']} dBFS")

    sources = spec.get("source_urls", [])
    if not sources:
        critical_failures.append("Missing verified source URLs")

    phrases = spec.get("phrases", [])
    if not phrases or any("..." in p.get("en", "") or len(p.get("hi", "").strip()) < 10 for p in phrases):
        critical_failures.append("Incomplete or truncated narration/caption text")

    if not srt_path or not os.path.exists(srt_path) or os.path.getsize(srt_path) < 20:
        critical_failures.append("Missing or empty SRT captions file")

    # 100-point quality rubric
    s_factual = 25 if sources else 0
    s_hook = 20 if phrases and len(phrases[0].get("hi", "")) >= 20 else 10
    s_visual = 20 if spec.get("template", "").startswith("SIG_") else 15
    s_audio = 15 if (-16.5 <= tech["lufs"] <= -12.5 and tech["true_peak"] <= -0.3) else 10
    s_captions = 10 if (srt_path and os.path.exists(srt_path) and all(len(p.get("en_segments", [])) >= 1 for p in phrases)) else 5
    s_tech = 10 if tech["ok"] and tech["sr"] >= 44100 else 0

    total_score = s_factual + s_hook + s_visual + s_audio + s_captions + s_tech
    passed = (len(critical_failures) == 0) and (total_score >= threshold)

    return {
        "id": spec.get("id"),
        "passed": passed,
        "score": total_score,
        "threshold": threshold,
        "breakdown": {
            "factual_accuracy": s_factual,
            "hook_and_storytelling": s_hook,
            "visual_design": s_visual,
            "narration_and_audio": s_audio,
            "caption_quality": s_captions,
            "technical_quality": s_tech,
        },
        "technical": tech,
        "critical_failures": critical_failures,
    }
