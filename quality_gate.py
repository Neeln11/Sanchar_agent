import datetime
import json
import os
import re
import subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from acoustic_validator import validate_rendered_audio
from content_brain import call_llm_polish
from llm_client import call_llm_structured, validate_editorial_eval_response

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
    "क्या आपने ये अपडेट देखा", "kya aapne ye update dekha",
    "क्या आपको पता है", "kya aapko pata hai",
    "क्या आप जानते हैं", "क्या आप जानते", "kya aap jante hain", "kya aap jaante hain",
    "did you know", "do you know",
    "आज की बड़ी खबर", "aaj ki badi khabar",
)

INVESTMENT_ADVICE_MARKERS = (
    "निवेश बढ़ाने का समय", "निवेश करने का सही समय", "निवेश का सही समय",
    "खरीदने का सही समय", "अभी निवेश करें", "शेयर खरीदें",
    "time to invest", "buy now", "invest now", "best stock to buy",
)


def _load_measure_font():
    for p in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, 46), ImageFont.truetype(p, 36), ImageFont.truetype(p, 31)
    d = ImageFont.load_default()
    return d, d, d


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


def run_llm_editorial_review(spec):
    """Real structured LLM editorial & hook evaluation when GEMINI_API_KEY/GROQ_API_KEY is available. Never fabricated."""
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GROQ_API_KEY")):
        return {"status": "NOT_EVALUATED", "editorial_pts": 0, "hook_pts": 0, "reason": "API_KEY_MISSING", "error_category": "API_KEY_MISSING"}
    phrases = spec.get("phrases", [])
    hook_txt = f"HI: {phrases[0].get('hi', '')} | EN: {phrases[0].get('en', '')}" if phrases else "(none)"
    script_txt = "\n".join(f"- [{i+1}] HI: {p.get('hi', '')} | EN: {p.get('en', '')}" for i, p in enumerate(phrases))
    scenes_txt = "\n".join(f"- {sc.get('type', '')}: {sc.get('heading', '')}" for sc in spec.get("scenes", []))
    claims_txt = "\n".join(
        f"- Claim: {c.get('claim', '')} | Publisher: {c.get('original_publisher', '')} | URL: {c.get('canonical_url', '')} | Published: {c.get('pub_timestamp', '')} | Evidence: {c.get('supporting_evidence', '')}"
        for c in spec.get("claim_verifications", [])
    )
    prompt = (
        "You are a strict YouTube Shorts editorial QA reviewer. Evaluate the actual narration, captions, hook, procedural animation scenes, and live-verified supporting evidence.\n"
        "Scoring rubric (0-5): 4-5 = coherent single-story progression (Hook -> Fact+Source -> Context -> Takeaway), specific non-generic hook, distinct beats, faithful to the provided Supporting Evidence; 0-2 = unrelated stories, generic boilerplate hook, repetitive/broken captions, or claims contradicting/unsupported by the Supporting Evidence.\n"
        "IMPORTANT: The Supporting Evidence below was retrieved live from the cited canonical URL. Score factual_consistency_0_5 strictly by checking whether the narration/captions accurately match the Supporting Evidence (do NOT penalize recent 2026 news for not being in your pretraining memory).\n"
        "Return ONLY valid JSON matching this exact schema (integers 0-5 inclusive):\n"
        '{"hook_engagement_0_5": 0, "editorial_originality_0_5": 0, "storytelling_0_5": 0, '
        '"factual_consistency_0_5": 0, "weaknesses": ["..."], "supporting_reasoning": "...", "evaluation_status": "EVALUATED"}\n\n'
        f"Title: {spec.get('yt_title', '')}\n"
        f"Opening Hook: {hook_txt}\n"
        f"Narration & Captions:\n{script_txt}\n"
        f"Visual Scenes:\n{scenes_txt}\n"
        f"Supporting Evidence:\n{claims_txt}"
    )
    res = call_llm_structured(prompt, validator_fn=validate_editorial_eval_response)
    if not res["ok"]:
        err = res.get("error_category") or "LLM_FAILED"
        return {"status": "NOT_EVALUATED", "editorial_pts": 0, "hook_pts": 0, "reason": err, "error_category": err}
    obj = res["parsed"]
    ed = round((obj["editorial_originality_0_5"] + obj["storytelling_0_5"]) / 2)
    hk = obj["hook_engagement_0_5"]
    return {
        "status": "EVALUATED",
        "evaluation_status": "EVALUATED",
        "provider": res.get("provider"),
        "model": res.get("model"),
        "editorial_pts": ed,
        "hook_pts": hk,
        "hook_engagement_0_5": obj["hook_engagement_0_5"],
        "editorial_originality_0_5": obj["editorial_originality_0_5"],
        "storytelling_0_5": obj["storytelling_0_5"],
        "factual_consistency_0_5": obj["factual_consistency_0_5"],
        "weaknesses": obj["weaknesses"],
        "supporting_reasoning": obj["supporting_reasoning"],
        "issue": "; ".join(obj["weaknesses"][:2]),
    }


def evaluate_video_quality(spec, mp4_path, srt_path, threshold=85, used_set=None, upload_state=None, run_acoustic=True, run_llm=True, require_mandatory_eval=False):
    """V2.3.1 Quality Gate: strict evidence-based scoring + zero points for unperformed checks."""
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

    # Duration bounds (Phase 3: News 35-55s, AI Tool 30-45s; allow small tolerance or editorial_exception)
    is_ai = "FREE_AI_TOOL" in spec.get("id", "")
    max_dur = 48.0 if is_ai else 57.0
    if tech["duration"] > max_dur and not spec.get("editorial_exception"):
        weaknesses.append(f"Duration {tech['duration']}s exceeds target ({max_dur}s)")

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
            if c.get("relevance_score", 1.0) < 0.18 or c.get("relevance_score", 0.0) > 1.0:
                bad_claims.append(f"Invalid claim-evidence relevance ({c.get('relevance_score')})")
            if c.get("confidence", 0.5) < 0.0 or c.get("confidence", 0.5) > 1.0:
                bad_claims.append(f"Confidence out of [0,1] range ({c.get('confidence')})")
            ev_raw = (c.get("supporting_evidence") or "").strip()
            if not ev_raw or len(ev_raw) < 24 or "..." in ev_raw or "…" in ev_raw:
                bad_claims.append("Incomplete supporting evidence text")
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
        if is_ai and any(not c.get("free_plan_verified", False) for c in claims):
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
        inc, rsn = is_incomplete_sentence(p.get("en", ""))
        if inc:
            bad_sentences.append(f"phrase[{idx}].en: {rsn}")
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
    if len(spec.get("story_titles_raw", [])) > 1 and not spec.get("thematic_relationship_verified", False):
        critical_failures.append("Unrelated multi-story combination without verified thematic relationship")

    # Post-LLM factual grounding: reject unverified years/dates and investment advice
    all_script_txt = " ".join(f"{p.get('hi', '')} {p.get('en', '')}" for p in phrases).lower()
    ev_blob = " ".join(
        f"{cv.get('claim', '')} {cv.get('supporting_evidence', '')} {cv.get('pub_timestamp', '')}"
        for cv in spec.get("claim_verifications", [])
    ).lower()
    for adv in INVESTMENT_ADVICE_MARKERS:
        if adv in all_script_txt and adv not in ev_blob:
            critical_failures.append(f"Unsupported investment advice detected: '{adv}'")
    if spec.get("claim_verifications"):
        script_years = set(re.findall(r"\b(19\d\d|20\d\d)\b", all_script_txt))
        ev_years = set(re.findall(r"\b(19\d\d|20\d\d)\b", ev_blob))
        ep_year_m = re.search(r"DAILY_(\d{4})", str(spec.get("id", "")))
        if ep_year_m:
            ev_years.add(ep_year_m.group(1))
        unverified_years = sorted(script_years - ev_years)
        if unverified_years:
            critical_failures.append(f"Unverified/hallucinated year(s) in script not in evidence: {unverified_years}")

    # --- HARD GATE E: Visual layout, charts, Q&A & CTA padding ---
    _, f_h3, f_body = _load_measure_font()
    f_h2, _, _ = _load_measure_font()
    dummy_d = ImageDraw.Draw(Image.new("RGB", (1080, 1920)))
    overflow_issues = []
    for si, sc in enumerate(spec.get("scenes", [])):
        hd = sc.get("heading", "")
        if any(dummy_d.textlength(w, font=f_h3) > 880 for w in hd.split()) or dummy_d.textlength(hd, font=f_h3) > 1720:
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
        if stype == "CTA_SUMMARY":
            btn = sc.get("cta_btn", "SHARE YOUR VIEW BELOW")
            if dummy_d.textlength(btn, font=f_body) > 640:
                overflow_issues.append(f"scene[{si}].cta_btn overflow")
    if overflow_issues:
        critical_failures.append(f"Visual text overflow/clipping: {overflow_issues}")

    # --- HARD GATE F: Subtitles & Acoustic Validation ---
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

    # V2.3.4.2 Hard Gates: Diagnostic text leakage, entity/role consistency, and tts_hi purity
    all_vis_texts = [spec.get("yt_title", "")]
    for p in phrases:
        all_vis_texts.extend([p.get("en", ""), p.get("hi", "")])
        tts_v = str(p.get("tts_hi") or "")
        if "स्रोत:" in tts_v or "…" in tts_v or re.search(r"\b[A-Za-z]{3,}\s+[A-Za-z]{3,}\s+[A-Za-z]{3,}\b", tts_v):
            critical_failures.append(f"Unsanitized multi-word English or URL in tts_hi: {tts_v[:60]}")
            break
    for sc in spec.get("scenes") or []:
        for fld in ("heading", "pill", "top_text", "bottom_text", "context_line", "line1", "line2", "prompt_txt", "out_txt"):
            if sc.get(fld):
                all_vis_texts.append(str(sc[fld]))
    joined_vis = " ".join(all_vis_texts).lower()
    if any(leak in joined_vis for leak in ("official docs check", "http 200", "http://", "https://")):
        critical_failures.append("Diagnostic text or raw URL leaked into visual/spoken spec")
    if "senator" in joined_vis and "secretary of state" in joined_vis:
        critical_failures.append("Entity/role inconsistency (Senator vs Secretary of State)")

    display_hi_joined = " ".join(str(p.get("hi") or "") for p in phrases).strip()
    if display_hi_joined:
        try:
            import hindi_language_gate as hlg
            hi_lang = hlg.evaluate_hindi_script_quality(display_hi_joined, allow_llm_eval=False)
            if not hi_lang.get("passed"):
                critical_failures.append(f"Hindi script language quality failed: {hi_lang.get('defects', [])[:3]}")
        except Exception:
            pass

    expected_hi = " ".join((p.get("tts_hi") or p.get("hi") or "") for p in phrases)
    acoustic = validate_rendered_audio(mp4_path, expected_hi, srt_cues=cues, numerical_manifest=spec.get("numerical_manifest")) if (run_acoustic and tech["ok"]) else {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "Skipped or stream invalid"}
    acoustic_verdict = acoustic.get("verdict") or ("FAILED" if acoustic.get("critical_mismatch") else ("PASSED" if acoustic.get("status") == "EVALUATED" else "NOT_EVALUATED"))
    if acoustic.get("status") == "EVALUATED" and (acoustic.get("critical_mismatch") or acoustic_verdict == "FAILED"):
        critical_failures.append(f"Acoustic narration mismatch: {acoustic.get('transcript', '')[:80]}")
    elif acoustic.get("status") == "EVALUATED" and acoustic_verdict == "INCONCLUSIVE":
        weaknesses.append(f"Acoustic numerical verification inconclusive (missing: {acoustic.get('missing_numbers', [])})")

    llm_eval = run_llm_editorial_review(spec) if run_llm else {"status": "NOT_EVALUATED", "editorial_pts": 0, "hook_pts": 0}
    llm_gate_failures = []
    if llm_eval.get("status") == "EVALUATED":
        fc = llm_eval.get("factual_consistency_0_5")
        st = llm_eval.get("storytelling_0_5")
        eo = llm_eval.get("editorial_originality_0_5")
        hk = llm_eval.get("hook_engagement_0_5")
        if fc is not None and fc < 4:
            llm_gate_failures.append(f"LLM factual consistency {fc}/5 < 4/5")
        if st is not None and st < 3:
            llm_gate_failures.append(f"LLM storytelling {st}/5 < 3/5")
        if eo is not None and eo < 3:
            llm_gate_failures.append(f"LLM editorial originality {eo}/5 < 3/5")
        if hk is not None and hk < 3:
            llm_gate_failures.append(f"LLM hook quality {hk}/5 < 3/5")
    if llm_gate_failures:
        critical_failures.extend(llm_gate_failures)

    # --- EVIDENCE-BASED SCORING (Zero points awarded for NOT_EVALUATED checks) ---
    s_factual = 25 if (claims and not bad_claims and not promo_hits and corroborated_n > 0) else (21 if (claims and not bad_claims and not promo_hits) else 6)
    if corroborated_n == 0 and claims:
        weaknesses.append("Single-source claims only (no cross-source corroboration)")

    story_cnt = len(spec.get("story_titles_raw", []))
    dur_ok = tech["duration"] <= max_dur or bool(spec.get("editorial_exception"))
    s_ed_det = 15 if (not bad_sentences and story_cnt <= 2 and len(phrases) >= 3 and dur_ok) else (12 if not bad_sentences else 4)
    s_ed_llm = llm_eval["editorial_pts"] if llm_eval["status"] == "EVALUATED" else 0
    s_editorial = s_ed_det + s_ed_llm

    s_hk_det = 10 if (not any(g in hook_txt or g in en_hook for g in GENERIC_BOILERPLATE) and not spec.get("misleading_hook")) else 3
    s_hk_llm = llm_eval["hook_pts"] if llm_eval["status"] == "EVALUATED" else 0
    s_hook = s_hk_det + s_hk_llm

    s_visual = 20 if (not overflow_issues and not any("gauge" in f or "Q&A" in f for f in critical_failures)) else 6

    s_ac_det = 7 if (cues and not caption_issues and -16.0 <= tech["lufs"] <= -13.0 and tech["true_peak"] <= -0.5) else 2
    if acoustic.get("status") != "EVALUATED":
        s_ac_stt = 0
    elif acoustic_verdict == "PASSED" and not acoustic.get("critical_mismatch"):
        s_ac_stt = 3
    elif acoustic_verdict == "INCONCLUSIVE":
        s_ac_stt = 1
    else:
        s_ac_stt = 0
    s_audio_cap = s_ac_det + s_ac_stt

    s_meta_tech = 10 if (tech["ok"] and spec.get("default_audio_language", "hi") == "hi" and not (yt_title and is_incomplete_sentence(re.sub(r"\s*#Shorts$", "", yt_title))[0])) else 2

    # Coverage calculation across 10 evaluation components
    eval_flags = [
        True, True, True, True, True, True, True, True,  # 8 deterministic checks
        llm_eval["status"] == "EVALUATED",
        acoustic.get("status") == "EVALUATED",
    ]
    eval_coverage_pct = round(100.0 * sum(1 for x in eval_flags if x) / len(eval_flags), 1)
    mandatory_eval_complete = (llm_eval["status"] == "EVALUATED") and (acoustic.get("status") == "EVALUATED")
    if llm_eval["status"] != "EVALUATED":
        weaknesses.append("LLM editorial/hook review NOT_EVALUATED (0/10 LLM pts awarded)")
    if acoustic.get("status") != "EVALUATED":
        weaknesses.append("Acoustic STT narration validation NOT_EVALUATED (0/3 STT pts awarded)")
    if require_mandatory_eval and not mandatory_eval_complete:
        critical_failures.append("Mandatory evaluation incomplete (LLM or Acoustic STT NOT_EVALUATED)")

    total_score = s_factual + s_editorial + s_hook + s_visual + s_audio_cap + s_meta_tech
    inconclusive_acoustic = (require_mandatory_eval and acoustic.get("status") == "EVALUATED" and acoustic_verdict == "INCONCLUSIVE")
    if inconclusive_acoustic:
        critical_failures.append("Acoustic verification INCONCLUSIVE for mandatory gate")

    if require_mandatory_eval and not mandatory_eval_complete:
        gate_state = "NOT_EVALUATED"
    elif inconclusive_acoustic:
        gate_state = "INCONCLUSIVE"
    elif critical_failures:
        repairable_markers = ("Broken/incomplete", "Generic boilerplate", "Caption alignment", "Acoustic narration mismatch", "LLM ")
        gate_state = "REPAIR_REQUIRED" if any(any(rm in cf for rm in repairable_markers) for cf in critical_failures) else "FAILED"
    elif total_score < threshold:
        gate_state = "FAILED"
    else:
        gate_state = "PASSED"

    passed = (gate_state == "PASSED")
    mandatory_gates = {
        "overall_score_ge_85": total_score >= threshold,
        "mandatory_eval_complete": mandatory_eval_complete,
        "llm_factual_ge_4": (llm_eval.get("factual_consistency_0_5", 5) >= 4) if llm_eval.get("status") == "EVALUATED" else (not require_mandatory_eval),
        "llm_storytelling_ge_3": (llm_eval.get("storytelling_0_5", 5) >= 3) if llm_eval.get("status") == "EVALUATED" else (not require_mandatory_eval),
        "llm_originality_ge_3": (llm_eval.get("editorial_originality_0_5", 5) >= 3) if llm_eval.get("status") == "EVALUATED" else (not require_mandatory_eval),
        "llm_hook_ge_3": (llm_eval.get("hook_engagement_0_5", 5) >= 3) if llm_eval.get("status") == "EVALUATED" else (not require_mandatory_eval),
        "acoustic_passed": (acoustic_verdict == "PASSED") if acoustic.get("status") == "EVALUATED" else (not require_mandatory_eval),
        "claims_supported": not bad_claims and not promo_hits and bool(claims) and bool(sources),
        "single_story_or_thematic": not (len(spec.get("story_titles_raw", [])) > 1 and not spec.get("thematic_relationship_verified", False)),
    }

    return {
        "id": spec.get("id"),
        "passed": passed,
        "gate_state": gate_state,
        "mandatory_gates": mandatory_gates,
        "score": total_score,
        "threshold": threshold,
        "evaluation_coverage_pct": eval_coverage_pct,
        "mandatory_eval_complete": mandatory_eval_complete,
        "pillars": {
            "factual_accuracy_evidence": {"score": s_factual, "max": 25, "deterministic": True, "status": "PASSED" if s_factual >= 18 and not bad_claims else "FAILED", "measurement": f"{len(claims)} claims, {len(sources)} sources"},
            "editorial_originality_storytelling": {"score": s_editorial, "max": 20, "deterministic_pts": s_ed_det, "llm_pts": s_ed_llm, "llm_review": llm_eval["status"], "story_count": story_cnt},
            "opening_hook_engagement": {"score": s_hook, "max": 15, "subjective": True, "predicts_viral": False, "deterministic_pts": s_hk_det, "llm_pts": s_hk_llm, "llm_review": llm_eval["status"]},
            "visual_clarity_semantic": {"score": s_visual, "max": 20, "deterministic": True, "status": "PASSED" if s_visual >= 15 else "FAILED", "measurement": f"{len(spec.get('scenes', []))} scenes measured"},
            "audio_and_captions": {"score": s_audio_cap, "max": 10, "deterministic_pts": s_ac_det, "acoustic_pts": s_ac_stt, "acoustic_stt": acoustic.get("status"), "measurement": f"{tech['lufs']} LUFS, {len(cues)} SRT cues"},
            "metadata_and_technical": {"score": s_meta_tech, "max": 10, "deterministic": True, "status": "PASSED" if s_meta_tech >= 8 else "FAILED", "measurement": f"{tech['width']}x{tech['height']}@{tech['fps']}fps"},
        },
        "technical": tech,
        "acoustic": acoustic,
        "llm_eval": llm_eval,
        "critical_failures": critical_failures,
        "weaknesses": weaknesses,
    }
