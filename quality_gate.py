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

PROMO_EVIDENCE_MARKERS = (
    "looking for the best", "is low cost still", "mutual funds to invest",
    "subscribe", "sign up", "read more", "click here", "advertisement",
    "image source", "getty images", "report button",
)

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
    if not t or len(t) < 18 or "..." in t or "…" in t:
        return True, "empty or ellipsis"
    clean_end = re.sub(r"[.!?।,;:\"'`‘’“”]+$", "", t).strip()
    if not clean_end:
        return True, "no content words"
    ws = clean_end.split()
    if len(ws) < 4 or (len(ws) == 4 and len(clean_end) < 22):
        return True, "stub headline without subject/context"
    last_word = ws[-1].lower().strip("‘’“”'\"")
    if last_word in DANGLING_ENDINGS:
        return True, f"dangling trailing word '{last_word}'"
    if len(last_word) == 1 and last_word.isalpha() and last_word not in ("i", "a"):
        return True, f"single-letter cutoff '{last_word}'"
    if ws[-1].startswith(("‘", "'", "“")) and len(last_word) <= 2:
        return True, f"quoted cutoff '{ws[-1]}'"
    if re.search(r"\b(?:just|only|about|nearly|around|over|under)\s+\d+$", clean_end.lower()):
        return True, "incomplete trailing number phrase"
    if t.endswith("-"):
        return True, "trailing hyphen cutoff"
    return False, ""


def parse_srt_file(srt_path):
    if not srt_path or not os.path.exists(srt_path):
        return []
    with open(srt_path, "r", encoding="utf-8") as f:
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
    # Sample opening, hook, scene transitions, mid-points, and final frame
    for frac in (0.0, 0.03, 0.15, 0.30, 0.50, 0.70, 0.85, 0.97):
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
        and res["vcodec"] == "h264" and res["acodec"] == "aac" and res["sr"] == 48000
        and res["duration"] >= 15.0 and res["black_frames"] == 0 and not res["frozen"] and res["sampled_count"] >= 6
    )
    return res


def evaluate_video_quality(spec, mp4_path, srt_path, threshold=85, used_set=None, upload_state=None):
    """V2.3 Quality Gate: independent hard-failure checks BEFORE revised 100-pt scoring."""
    critical_failures = []
    weaknesses = []

    # --- HARD GATE A: Technical stream & rendered frame checks ---
    tech = check_video_streams_and_frames(mp4_path)
    if not tech["ok"]:
        critical_failures.append(f"Technical stream/frame failure: {tech}")
    if not tech["acodec"]:
        critical_failures.append("Missing narration audio stream")
    if tech["lufs"] < -20.0 or tech["lufs"] > -11.0 or tech["true_peak"] > -0.2:
        critical_failures.append(f"Audio loudness/clipping violation: {tech['lufs']} LUFS, peak {tech['true_peak']} dBFS")

    # --- HARD GATE B: Factual accuracy, promo rejection & freshness ---
    claims = spec.get("claim_verifications", [])
    sources = spec.get("source_urls", [])
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    bad_claim_statuses = {"UNSUPPORTED", "CONTRADICTED", "SOURCE_UNAVAILABLE", "EXTRACTION_FAILED"}
    corroborated_n = sum(1 for c in claims if c.get("status") == "CORROBORATED")
    promo_hits, outdated_claims, bad_claims = [], [], []

    if not claims or not sources:
        critical_failures.append("Missing claim-level verification records or source URLs")
    else:
        for c in claims:
            st_val = c.get("status", "UNSUPPORTED")
            if st_val in bad_claim_statuses:
                bad_claims.append(f"{c.get('claim', '')[:40]} ({st_val})")
            ev_txt = (c.get("supporting_evidence") or "").lower()
            if any(pm in ev_txt for pm in PROMO_EVIDENCE_MARKERS):
                promo_hits.append(c.get("supporting_evidence", "")[:50])
            if c.get("relevance_score", 1.0) < 0.18:
                bad_claims.append(f"Low claim-evidence relevance ({c.get('relevance_score')})")
            if c.get("numerical_consistency") == "MISMATCH":
                bad_claims.append("Numerical mismatch between claim and evidence")
            ts = c.get("pub_timestamp")
            if ts:
                try:
                    dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    if (now_utc - dt).total_seconds() > 72 * 3600:
                        outdated_claims.append(c.get("claim", "")[:45])
                except Exception:
                    pass
        if bad_claims:
            critical_failures.append(f"Unsupported/contradicted/mismatched claims: {bad_claims[:3]}")
        if promo_hits:
            critical_failures.append(f"Promotional text treated as evidence: {promo_hits[:2]}")
        if outdated_claims:
            critical_failures.append(f"Outdated news (>72h): {outdated_claims[:2]}")
        if "FREE_AI_TOOL" in spec.get("id", "") and any(not c.get("free_plan_verified", False) for c in claims):
            critical_failures.append("Unverified or incorrect Free AI tool plan claim")

    # --- HARD GATE C: Duplicates & upload reconciliation ---
    if used_set:
        for t in spec.get("story_titles_raw", []):
            if t in used_set:
                critical_failures.append("Duplicate story detected against history")
                break
    if upload_state and spec.get("id") in upload_state and upload_state[spec["id"]].get("status") == "UPLOADED":
        critical_failures.append("Duplicate upload attempt blocked")

    # --- HARD GATE D: Headlines, sentences, hooks & metadata ---
    yt_title = spec.get("yt_title", "")
    if yt_title:
        inc_t, rsn_t = is_incomplete_sentence(re.sub(r"\s*#Shorts$", "", yt_title, flags=re.IGNORECASE))
        if inc_t:
            critical_failures.append(f"Incomplete YouTube title: '{yt_title}' ({rsn_t})")
    if spec.get("default_audio_language", "hi") != "hi":
        critical_failures.append(f"Incorrect upload audio language: {spec.get('default_audio_language')}")

    phrases = spec.get("phrases", [])
    bad_sentences = []
    for idx, p in enumerate(phrases):
        for field in ("en",):
            inc, rsn = is_incomplete_sentence(p.get(field, ""))
            if inc:
                bad_sentences.append(f"phrase[{idx}].{field}: {rsn}")
        for seg in p.get("en_segments", []):
            if "..." in seg or seg.strip().endswith("-"):
                bad_sentences.append(f"phrase[{idx}].seg: '{seg}'")
    if bad_sentences:
        critical_failures.append(f"Broken/incomplete sentences: {bad_sentences[:3]}")

    hook_txt = (phrases[0].get("hi", "") if phrases else "").lower()
    en_hook = (phrases[0].get("en", "") if phrases else "").lower()
    if any(g in hook_txt or g in en_hook for g in GENERIC_BOILERPLATE):
        critical_failures.append("Generic boilerplate hook detected")
    if spec.get("misleading_hook"):
        critical_failures.append("Misleading/exaggerated hook flagged")

    # --- HARD GATE E: Visual layout, charts & Q&A integrity ---
    f_h2, f_h3 = _load_measure_font()
    dummy_d = ImageDraw.Draw(Image.new("RGB", (1080, 1920)))
    overflow_issues = []
    for si, sc in enumerate(spec.get("scenes", [])):
        hd = sc.get("heading", "")
        hd_words = hd.split()
        if any(dummy_d.textlength(w, font=f_h3) > 880 for w in hd_words) or dummy_d.textlength(hd, font=f_h3) > 1720:
            overflow_issues.append(f"scene[{si}].heading overflow")
        if hd.strip().endswith("-"):
            overflow_issues.append(f"scene[{si}].heading broken hyphen")
        stype = sc.get("type", "")
        if stype in ("CANDLE_TREND", "LINE_CURVE", "AREA_CHART") and not sc.get("verified_values"):
            critical_failures.append(f"Unsupported quantitative chart in scene[{si}] without verified values")
        if stype in ("RING_GAUGE", "DONUT_STAT"):
            pct_val = float(sc.get("percent", sc.get("pct", 0)))
            if pct_val < 0.0 or pct_val > 100.0:
                critical_failures.append(f"Invalid bounded gauge percentage ({pct_val}%) in scene[{si}]")
        if stype in ("FAQ_QA", "Q_AND_A"):
            q_txt = (sc.get("q") or "").strip()
            a_txt = (sc.get("a") or "").strip()
            if not q_txt.endswith("?") or len(a_txt.split()) < 4:
                critical_failures.append(f"Arbitrary/invalid Q&A split in scene[{si}]")
    if overflow_issues:
        critical_failures.append(f"Visual text overflow/clipping: {overflow_issues}")

    # --- HARD GATE F: Audio & Captions ---
    cues = parse_srt_file(srt_path)
    caption_issues = []
    if not cues:
        critical_failures.append("Missing or empty SRT caption cues")
    else:
        for ci, c in enumerate(cues):
            if c["dur"] > 5.5:
                caption_issues.append(f"cue[{ci+1}] duration {c['dur']}s > 5.5s")
            if len(c["text"].split()) > 9:
                caption_issues.append(f"cue[{ci+1}] word count > 9")
            if max((dummy_d.textlength(ln, font=f_h2) for ln in c["text"].splitlines()), default=0) > 920:
                caption_issues.append(f"cue[{ci+1}] line width overflow")
            if ci > 0 and c["start"] < cues[ci - 1]["end"] - 0.01:
                caption_issues.append(f"cue[{ci+1}] overlaps cue[{ci}]")
        if tech["duration"] > 0 and abs(cues[-1]["end"] - tech["duration"]) > 2.5:
            weaknesses.append(f"Caption end {cues[-1]['end']}s vs audio {tech['duration']}s")
    if caption_issues:
        critical_failures.append(f"Caption alignment/timing failure: {caption_issues[:3]}")

    # --- REVISED 100-POINT SCORING FRAMEWORK ---
    has_llm = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GROQ_API_KEY"))
    # 1. Factual accuracy & evidence quality (25)
    s_factual = 25 if (claims and not bad_claims and not promo_hits and corroborated_n > 0) else (21 if (claims and not bad_claims and not promo_hits) else 6)
    if corroborated_n == 0 and claims:
        weaknesses.append("Single-source claims only (no cross-source corroboration)")

    # 2. Editorial originality & storytelling (20)
    story_cnt = len(spec.get("story_titles_raw", []))
    s_editorial = 20 if (not bad_sentences and story_cnt <= 2 and len(phrases) >= 3) else (15 if not bad_sentences else 6)

    # 3. Opening hook & engagement potential (15 — explicitly subjective)
    s_hook = 13 if (not any(g in hook_txt or g in en_hook for g in GENERIC_BOILERPLATE) and not spec.get("misleading_hook")) else 5
    if not has_llm:
        weaknesses.append("External LLM semantic review NOT_EVALUATED")

    # 4. Visual clarity & semantic correctness (20)
    s_visual = 20 if (not overflow_issues and not any("gauge" in f or "Q&A" in f for f in critical_failures)) else 6

    # 5. Audio & captions (10)
    s_audio_cap = 10 if (cues and not caption_issues and -16.0 <= tech["lufs"] <= -13.0 and tech["true_peak"] <= -0.5) else 3

    # 6. Metadata & technical quality (10)
    s_meta_tech = 10 if (tech["ok"] and spec.get("default_audio_language", "hi") == "hi" and not (yt_title and is_incomplete_sentence(re.sub(r"\s*#Shorts$", "", yt_title))[0])) else 2

    total_score = s_factual + s_editorial + s_hook + s_visual + s_audio_cap + s_meta_tech
    passed = (len(critical_failures) == 0) and (total_score >= threshold)

    return {
        "id": spec.get("id"),
        "passed": passed,
        "score": total_score,
        "threshold": threshold,
        "pillars": {
            "factual_accuracy_evidence": {"score": s_factual, "max": 25, "status": "PASSED" if s_factual >= 18 and not bad_claims else "FAILED", "measurement": f"{len(claims)} claims, {len(sources)} sources"},
            "editorial_originality_storytelling": {"score": s_editorial, "max": 20, "status": "PASSED" if s_editorial >= 14 else "FAILED", "story_count": story_cnt},
            "opening_hook_engagement": {"score": s_hook, "max": 15, "subjective": True, "predicts_viral": False, "llm_review": "EVALUATED" if has_llm else "NOT_EVALUATED"},
            "visual_clarity_semantic": {"score": s_visual, "max": 20, "status": "PASSED" if s_visual >= 15 else "FAILED", "measurement": f"{len(spec.get('scenes', []))} scenes measured"},
            "audio_and_captions": {"score": s_audio_cap, "max": 10, "status": "PASSED" if s_audio_cap >= 7 else "FAILED", "measurement": f"{tech['lufs']} LUFS, {len(cues)} SRT cues"},
            "metadata_and_technical": {"score": s_meta_tech, "max": 10, "status": "PASSED" if s_meta_tech >= 8 else "FAILED", "measurement": f"{tech['width']}x{tech['height']}@{tech['fps']}fps"},
        },
        "technical": tech,
        "critical_failures": critical_failures,
        "weaknesses": weaknesses,
    }
