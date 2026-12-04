import datetime
import json
import os
import re
import subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"

DANGLING_ENDINGS = {
    "a", "an", "the", "to", "of", "in", "for", "and", "or", "with", "as", "by",
    "on", "at", "from", "that", "which", "who", "should", "would", "could",
    "will", "shall", "may", "might", "must", "is", "are", "was", "were",
    "has", "have", "had", "restores", "replaces", "claims", "says",
    "inc", "ltd", "corp",
}

GENERIC_BOILERPLATE = (
    "india news live updates", "major global update", "key india update",
    "tech & business shift", "breaking news", "दुनिया से बड़ी खबर",
    "भारत से आज की बड़ी अपडेट", "आज की पांच बड़ी खबरें",
)

def _load_measure_font():
    for p in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, 46), ImageFont.truetype(p, 36)
    return ImageFont.load_default(), ImageFont.load_default()

def is_incomplete_sentence(text):
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if not t or len(t) < 12 or "..." in t:
        return True, "empty or ellipsis"
    # Strip trailing punctuation to inspect final word
    clean_end = re.sub(r"[.!?।,;:\"'`]+$", "", t).strip()
    if not clean_end:
        return True, "no content words"
    last_word = clean_end.split()[-1].lower()
    if last_word in DANGLING_ENDINGS:
        return True, f"dangling trailing word '{last_word}'"
    # Single-letter cutoffs like "JELLYFISH ALTERNATIVES A"
    if len(last_word) == 1 and last_word.isalpha() and last_word not in ("i", "a"):
        return True, f"single-letter cutoff '{last_word}'"
    return False, "complete"

def parse_srt_file(srt_path):
    if not srt_path or not os.path.exists(srt_path):
        return []
    with open(srt_path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read().strip()
    cues = []
    for block in re.split(r"\r?\n\r?\n+", raw):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})", lines[1])
        if not m:
            continue
        s_t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000.0
        e_t = int(m.group(5)) * 3600 + int(m.group(6)) * 60 + int(m.group(7)) + int(m.group(8)) / 1000.0
        txt = "\n".join(lines[2:])
        cues.append({"start": s_t, "end": e_t, "dur": round(e_t - s_t, 3), "text": txt, "lines": len(lines[2:])})
    return cues

def check_video_streams_and_frames(mp4_path):
    res = {
        "ok": False, "width": 0, "height": 0, "fps": 0.0, "vcodec": "", "acodec": "",
        "sr": 0, "duration": 0.0, "lufs": -99.0, "true_peak": 0.0,
        "black_frames": 0, "frozen": False, "sampled_count": 0,
    }
    if not os.path.exists(mp4_path) or os.path.getsize(mp4_path) < 250_000:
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

    if res["acodec"]:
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
    for frac in (0.0, 0.03, 0.25, 0.50, 0.75, 0.96):
        idx = min(max(0, total_f - 1), int(total_f * frac))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if ok and fr is not None:
            if float(np.std(fr)) < 8.0:
                res["black_frames"] += 1
            sampled.append(fr)
    cap.release()
    res["sampled_count"] = len(sampled)
    if len(sampled) >= 2:
        diffs = [float(np.mean(np.abs(sampled[i].astype(np.float32) - sampled[i + 1].astype(np.float32)))) for i in range(len(sampled) - 1)]
        if max(diffs) < 1.5:
            res["frozen"] = True

    res["ok"] = (
        res["width"] == 1080 and res["height"] == 1920 and abs(res["fps"] - 30.0) < 0.5
        and "h264" in res["vcodec"] and "aac" in res["acodec"] and res["sr"] >= 44100
        and res["duration"] >= 15.0 and res["black_frames"] == 0 and not res["frozen"]
    )
    return res

def evaluate_video_quality(spec, mp4_path, srt_path, threshold=85, used_set=None, upload_state=None):
    """5-pillar evidence-based Quality Gate (never awards points merely for field existence)."""
    tech = check_video_streams_and_frames(mp4_path)
    cues = parse_srt_file(srt_path)
    critical_failures = []
    weaknesses = []

    # 1. Deterministic Technical Validation (10 pts)
    if not tech["ok"]:
        critical_failures.append(f"Technical stream/frame failure: {tech}")
    if not tech["acodec"]:
        critical_failures.append("Missing audio stream")
    if tech["lufs"] < -18.0 or tech["lufs"] > -11.0 or tech["true_peak"] > -0.2:
        critical_failures.append(f"Audio loudness/clipping violation: {tech['lufs']} LUFS, peak {tech['true_peak']} dBFS")
    s_tech = 10 if tech["ok"] and tech["sr"] >= 48000 else (7 if tech["ok"] else 0)

    # 2. Factual Verification (25 pts)
    claims = spec.get("claim_verifications", [])
    sources = spec.get("source_urls", [])
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    if not sources or not claims:
        critical_failures.append("Missing claim-level verification records or source URLs")
        s_factual = 0
    else:
        unverified = [c for c in claims if c.get("status") not in ("VERIFIED", "CORROBORATED")]
        outdated = []
        for c in claims:
            pt = c.get("pub_timestamp")
            if pt:
                try:
                    dt = datetime.datetime.fromisoformat(pt.replace("Z", "+00:00"))
                    if (now_utc - dt).total_seconds() > 72 * 3600:
                        outdated.append(c.get("claim", "")[:40])
                except Exception:
                    pass
        if unverified:
            critical_failures.append(f"Unverified claims present: {len(unverified)}")
        if outdated:
            critical_failures.append(f"Outdated news (>72h): {outdated}")
        if spec.get("id", "").endswith("FREE_AI_TOOL") and any(c.get("free_plan_verified") is False for c in claims):
            critical_failures.append("Unverified or incorrect Free AI tool plan claim")
        if used_set and any(t in used_set for t in spec.get("story_titles_raw", [])):
            critical_failures.append("Duplicate story detected against history")
        if upload_state and upload_state.get(spec.get("id", ""), {}).get("status") == "UPLOADED":
            critical_failures.append("Duplicate upload attempt blocked")
        corroborated_n = sum(1 for c in claims if c.get("status") == "CORROBORATED")
        s_factual = 25 if not unverified and not outdated and corroborated_n >= 1 else (21 if not unverified and not outdated else 10)
        if corroborated_n == 0 and not spec.get("id", "").endswith("FREE_AI_TOOL"):
            weaknesses.append("Single-source claims only (no cross-source corroboration)")

    # 3. Semantic Content & Hook Validation (20 pts)
    phrases = spec.get("phrases", [])
    bad_sentences = []
    for idx, p in enumerate(phrases):
        for fld in ("hi", "en"):
            inc, reason = is_incomplete_sentence(p.get(fld, ""))
            if inc:
                bad_sentences.append(f"phrase[{idx}].{fld}: {reason}")
    if bad_sentences:
        critical_failures.append(f"Incomplete sentences detected: {bad_sentences[:3]}")

    hook_txt = (phrases[0].get("hi", "") if phrases else "").lower()
    en_hook = (phrases[0].get("en", "") if phrases else "").lower()
    if any(g in hook_txt or g in en_hook for g in GENERIC_BOILERPLATE):
        critical_failures.append("Generic boilerplate hook detected")
    if spec.get("misleading_hook"):
        critical_failures.append("Misleading/exaggerated hook flagged")

    has_llm = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GROQ_API_KEY"))
    semantic_eval_status = "EVALUATED" if has_llm else "NOT_EVALUATED"
    s_hook = 18 if (not bad_sentences and not any(g in hook_txt or g in en_hook for g in GENERIC_BOILERPLATE)) else 5
    if not has_llm:
        weaknesses.append("External LLM semantic review NOT_EVALUATED (deterministic checks passed)")

    # 4. Visual Layout Validation (20 pts)
    f_h2, f_h3 = _load_measure_font()
    dummy_img = Image.new("RGB", (1080, 1920))
    dummy_d = ImageDraw.Draw(dummy_img)
    overflow_issues = []
    for si, sc in enumerate(spec.get("scenes", [])):
        hd = sc.get("heading", "")
        if dummy_d.textlength(hd, font=f_h2) > 960:
            overflow_issues.append(f"scene[{si}].heading overflow ({len(hd)} chars)")
        if sc.get("type") in ("CANDLE_TREND", "LINE_CURVE", "AREA_CHART") and not sc.get("verified_values"):
            critical_failures.append(f"Unsupported quantitative chart in scene[{si}] without verified values")
    if overflow_issues:
        critical_failures.append(f"Visual text overflow: {overflow_issues}")
    s_visual = 20 if (not overflow_issues and spec.get("template", "").startswith("SIG_")) else (14 if not overflow_issues else 5)

    # 5. Audio & Caption Alignment Validation (25 pts = 15 audio + 10 captions)
    caption_issues = []
    if not cues:
        critical_failures.append("Missing or empty SRT caption cues")
    else:
        for ci, c in enumerate(cues):
            if c["dur"] > 5.5:
                caption_issues.append(f"cue[{ci+1}] duration {c['dur']}s > 5.5s")
            if len(c["text"].split()) > 9:
                caption_issues.append(f"cue[{ci+1}] word count {len(c['text'].split())} > 9")
            if max((dummy_d.textlength(ln, font=f_h2) for ln in c["text"].splitlines()), default=0) > 920:
                caption_issues.append(f"cue[{ci+1}] line width overflow")
            if ci > 0 and c["start"] < cues[ci - 1]["end"] - 0.01:
                caption_issues.append(f"cue[{ci+1}] overlaps cue[{ci}]")
        if tech["duration"] > 0 and abs(cues[-1]["end"] - tech["duration"]) > 2.5:
            weaknesses.append(f"Caption end {cues[-1]['end']}s vs audio {tech['duration']}s")
    if caption_issues:
        critical_failures.append(f"Caption alignment/timing failure: {caption_issues[:3]}")

    s_audio = 15 if (-16.0 <= tech["lufs"] <= -13.0 and tech["true_peak"] <= -0.5) else 11
    s_captions = 10 if (cues and not caption_issues) else 0

    total_score = s_factual + s_hook + s_visual + s_audio + s_captions + s_tech
    passed = (len(critical_failures) == 0) and (total_score >= threshold)

    return {
        "id": spec.get("id"),
        "passed": passed,
        "score": total_score,
        "threshold": threshold,
        "pillars": {
            "deterministic_technical": {"score": s_tech, "max": 10, "status": "PASSED" if tech["ok"] else "FAILED", "measurement": f"{tech['width']}x{tech['height']}@{tech['fps']}fps, {tech['sr']}Hz"},
            "factual_verification": {"score": s_factual, "max": 25, "status": "PASSED" if s_factual >= 20 else "FAILED", "measurement": f"{len(claims)} claims, {len(sources)} sources"},
            "semantic_content_hook": {"score": s_hook, "max": 20, "status": "PASSED" if not bad_sentences else "FAILED", "llm_review": semantic_eval_status},
            "visual_layout": {"score": s_visual, "max": 20, "status": "PASSED" if not overflow_issues else "FAILED", "measurement": f"{len(spec.get('scenes', []))} scenes measured"},
            "audio_and_captions": {"score": s_audio + s_captions, "max": 25, "status": "PASSED" if not caption_issues and s_audio >= 11 else "FAILED", "measurement": f"{tech['lufs']} LUFS, {len(cues)} SRT cues"},
        },
        "technical": tech,
        "critical_failures": critical_failures,
        "weaknesses": weaknesses,
    }
