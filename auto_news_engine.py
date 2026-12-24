import argparse
import asyncio
from datetime import datetime
import json
import math
import os
import re
import subprocess
import wave
import cv2
import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pronunciation import clean_for_hindi_tts, compute_punctuation_pause

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"
BGM_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Source", "bgm")
OUT_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts")
THUMB_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Thumbnails")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)

W, H, FPS = 1080, 1920, 30
SR = 44100

TEMPLATES = {
    "CYBER_GRID": {
        "bg": (10, 18, 34), "grid": (20, 36, 68), "accent": (56, 189, 248),
        "pill": (30, 64, 175), "card": (16, 26, 48), "text": "#FFFFFF", "sub": "#CBD5E1",
        "bg_style": "grid", "banner_y": 70, "banner_col": (0, 0, 0)
    },
    "EDITORIAL_CARDS": {
        "bg": (14, 28, 24), "grid": (24, 52, 44), "accent": (16, 185, 129),
        "pill": (16, 100, 72), "card": (18, 38, 32), "text": "#F8FAFC", "sub": "#A7F3D0",
        "bg_style": "dots", "banner_y": 110, "banner_col": (10, 48, 36)
    },
    "NEON_WAVE": {
        "bg": (18, 12, 34), "grid": (38, 24, 68), "accent": (192, 132, 252),
        "pill": (109, 40, 217), "card": (28, 18, 52), "text": "#FFFFFF", "sub": "#E9D5FF",
        "bg_style": "waves", "banner_y": 75, "banner_col": (45, 16, 85)
    },
    "NEWSROOM_TICKER": {
        "bg": (22, 12, 16), "grid": (46, 20, 28), "accent": (239, 68, 68),
        "pill": (185, 28, 28), "card": (34, 18, 24), "text": "#FFFFFF", "sub": "#FECACA",
        "bg_style": "stripes", "banner_y": 80, "banner_col": (140, 20, 20)
    },
    "MINIMAL_DARK": {
        "bg": (15, 15, 18), "grid": (34, 34, 40), "accent": (245, 158, 11),
        "pill": (180, 83, 9), "card": (26, 26, 32), "text": "#FAFAFA", "sub": "#FDE68A",
        "bg_style": "hex", "banner_y": 90, "banner_col": (24, 24, 28)
    },
    "AURORA_BLUE": {
        "bg": (8, 20, 36), "grid": (18, 48, 78), "accent": (34, 211, 238),
        "pill": (14, 116, 144), "card": (12, 32, 54), "text": "#F0F9FF", "sub": "#BAE6FD",
        "bg_style": "aurora", "banner_y": 72, "banner_col": (8, 47, 73)
    },
    "SOLAR_AMBER": {
        "bg": (26, 16, 10), "grid": (56, 34, 18), "accent": (251, 146, 60),
        "pill": (194, 65, 12), "card": (40, 24, 14), "text": "#FFFBEB", "sub": "#FED7AA",
        "bg_style": "rings", "banner_y": 100, "banner_col": (67, 20, 7)
    },
    "MATRIX_MINT": {
        "bg": (8, 22, 14), "grid": (16, 54, 34), "accent": (74, 222, 128),
        "pill": (21, 128, 61), "card": (12, 34, 22), "text": "#F0FDF4", "sub": "#BBF7D0",
        "bg_style": "rain", "banner_y": 75, "banner_col": (5, 46, 22)
    },
    "COBALT_SLATE": {
        "bg": (15, 23, 42), "grid": (30, 41, 59), "accent": (96, 165, 250),
        "pill": (29, 78, 216), "card": (24, 34, 58), "text": "#F8FAFC", "sub": "#BFDBFE",
        "bg_style": "cross", "banner_y": 85, "banner_col": (23, 37, 84)
    },
    "ROSE_QUARTZ": {
        "bg": (28, 12, 24), "grid": (58, 24, 48), "accent": (244, 114, 182),
        "pill": (190, 24, 93), "card": (44, 18, 38), "text": "#FDF2F8", "sub": "#FBCFE8",
        "bg_style": "diamonds", "banner_y": 95, "banner_col": (80, 7, 36)
    },
    "VOLT_LIME": {
        "bg": (16, 20, 12), "grid": (34, 44, 24), "accent": (163, 230, 53),
        "pill": (77, 124, 15), "card": (26, 32, 18), "text": "#F7FEE7", "sub": "#D9F99D",
        "bg_style": "bars", "banner_y": 70, "banner_col": (26, 46, 5)
    },
    "OCEAN_DEPTH": {
        "bg": (6, 24, 38), "grid": (14, 52, 78), "accent": (45, 212, 191),
        "pill": (15, 118, 110), "card": (10, 38, 58), "text": "#F0FDFA", "sub": "#99F6E4",
        "bg_style": "bubbles", "banner_y": 105, "banner_col": (17, 94, 89)
    },
    "COPPER_TECH": {
        "bg": (24, 18, 16), "grid": (52, 38, 32), "accent": (251, 191, 36),
        "pill": (180, 83, 9), "card": (38, 28, 24), "text": "#FFFBEB", "sub": "#FDE68A",
        "bg_style": "circuit", "banner_y": 80, "banner_col": (69, 26, 3)
    },
    "FROST_INDIGO": {
        "bg": (12, 12, 36), "grid": (28, 28, 72), "accent": (129, 140, 248),
        "pill": (67, 56, 202), "card": (22, 22, 58), "text": "#EEF2FF", "sub": "#C7D2FE",
        "bg_style": "stars", "banner_y": 88, "banner_col": (30, 27, 75)
    },
    "CRIMSON_PULSE": {
        "bg": (20, 10, 12), "grid": (48, 18, 24), "accent": (248, 113, 113),
        "pill": (153, 27, 27), "card": (34, 16, 20), "text": "#FEF2F2", "sub": "#FECACA",
        "bg_style": "radar", "banner_y": 78, "banner_col": (69, 10, 10)
    },
    "UNMACHINE_GOLD": {
        "bg": (13, 13, 13), "grid": (34, 34, 34), "accent": (250, 204, 21),
        "pill": (250, 204, 21), "card": (22, 22, 22), "text": "#FFFFFF", "sub": "#9CA3AF",
        "bg_style": "grid", "banner_y": 78, "banner_col": (20, 20, 20)
    },
    "HEX_MESH": {
        "bg": (10, 18, 28), "grid": (26, 48, 72), "accent": (56, 189, 248),
        "pill": (3, 105, 161), "card": (16, 28, 44), "text": "#F0F9FF", "sub": "#BAE6FD",
        "bg_style": "hex", "banner_y": 78, "banner_col": (12, 42, 68)
    },
    "DNA_HELIX": {
        "bg": (16, 12, 30), "grid": (46, 32, 82), "accent": (167, 139, 250),
        "pill": (109, 40, 217), "card": (26, 20, 48), "text": "#F5F3FF", "sub": "#DDD6FE",
        "bg_style": "helix", "banner_y": 78, "banner_col": (46, 16, 101)
    },
    "SCANLINES": {
        "bg": (10, 20, 16), "grid": (24, 54, 42), "accent": (52, 211, 153),
        "pill": (4, 120, 87), "card": (14, 34, 26), "text": "#ECFDF5", "sub": "#A7F3D0",
        "bg_style": "scan", "banner_y": 78, "banner_col": (6, 78, 59)
    },
    "ORBIT_SPARKS": {
        "bg": (22, 14, 10), "grid": (58, 36, 22), "accent": (251, 146, 60),
        "pill": (194, 65, 12), "card": (36, 22, 16), "text": "#FFF7ED", "sub": "#FED7AA",
        "bg_style": "orbit", "banner_y": 78, "banner_col": (124, 45, 18)
    },
    "TRIANGLE_NET": {
        "bg": (14, 18, 24), "grid": (36, 46, 62), "accent": (96, 165, 250),
        "pill": (29, 78, 216), "card": (22, 28, 38), "text": "#EFF6FF", "sub": "#BFDBFE",
        "bg_style": "mesh", "banner_y": 78, "banner_col": (30, 58, 138)
    },
    "PULSE_GRID": {
        "bg": (18, 12, 20), "grid": (52, 28, 58), "accent": (244, 114, 182),
        "pill": (190, 24, 93), "card": (32, 18, 36), "text": "#FDF2F8", "sub": "#FBCFE8",
        "bg_style": "pulse_grid", "banner_y": 78, "banner_col": (131, 24, 67)
    },
    "METEOR_STREAKS": {
        "bg": (8, 12, 24), "grid": (24, 36, 68), "accent": (250, 204, 21),
        "pill": (30, 64, 175), "card": (14, 22, 42), "text": "#FFFFFF", "sub": "#CBD5E1",
        "bg_style": "meteors", "banner_y": 78, "banner_col": (23, 37, 84)
    },
    "EQ_SPECTRUM": {
        "bg": (14, 20, 12), "grid": (34, 52, 28), "accent": (163, 230, 53),
        "pill": (77, 124, 15), "card": (22, 32, 18), "text": "#F7FEE7", "sub": "#D9F99D",
        "bg_style": "spectrum", "banner_y": 78, "banner_col": (54, 83, 20)
    },
    "DEEP_INDIGO": {
        "bg": (11, 7, 24), "grid": (30, 19, 56), "accent": (139, 123, 255),
        "pill": (24, 18, 48), "card": (18, 13, 38), "text": "#FFFFFF", "sub": "#A5B4FC",
        "bg_style": "minimal", "banner_y": 78, "banner_col": (18, 12, 42)
    },
    "SIG_INTL_NAVY": {
        "bg": (7, 16, 36), "grid": (18, 38, 76), "accent": (56, 189, 248),
        "pill": (15, 42, 88), "card": (12, 26, 56), "text": "#F8FAFC", "sub": "#BAE6FD",
        "bg_style": "minimal", "banner_y": 78, "banner_col": (12, 28, 64)
    },
    "SIG_INDIA_SAFFRON": {
        "bg": (18, 18, 22), "grid": (46, 38, 32), "accent": (249, 115, 22),
        "pill": (124, 45, 18), "card": (28, 26, 30), "text": "#FFFBEB", "sub": "#FED7AA",
        "bg_style": "minimal", "banner_y": 78, "banner_col": (67, 20, 7)
    },
    "SIG_BIZ_EMERALD": {
        "bg": (10, 15, 13), "grid": (20, 44, 34), "accent": (16, 185, 129),
        "pill": (6, 95, 70), "card": (16, 26, 22), "text": "#ECFDF5", "sub": "#A7F3D0",
        "bg_style": "minimal", "banner_y": 78, "banner_col": (6, 78, 59)
    },
    "SIG_AI_INDIGO": {
        "bg": (11, 7, 24), "grid": (30, 19, 56), "accent": (139, 123, 255),
        "pill": (46, 28, 92), "card": (18, 13, 38), "text": "#FFFFFF", "sub": "#DDD6FE",
        "bg_style": "minimal", "banner_y": 78, "banner_col": (24, 16, 56)
    },
}

def pick_font(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

FONT_IMP = pick_font([
    "C:/Windows/Fonts/impact.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
])
FONT_ARB = pick_font([
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
])
FONT_AR = pick_font([
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
])

def load_fonts():
    return {
        "huge":  ImageFont.truetype(FONT_IMP, 110),
        "title": ImageFont.truetype(FONT_IMP, 72),
        "h2":    ImageFont.truetype(FONT_ARB, 46),
        "h3":    ImageFont.truetype(FONT_ARB, 36),
        "body":  ImageFont.truetype(FONT_ARB, 31),
        "small": ImageFont.truetype(FONT_AR,  26),
        "tag":   ImageFont.truetype(FONT_ARB, 28),
    }

F = load_fonts()

def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3

def get_audio_duration(path):
    p = subprocess.run([FFMPEG, "-i", path], stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", p.stderr)
    if m:
        return int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))
    return 3.0

def format_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def format_srt_time(sec):
    ms = int(round((sec % 1) * 1000))
    tot = int(sec)
    h, m, s = tot // 3600, (tot % 3600) // 60, tot % 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def normalize_render_text(text):
    """Replace unsupported Unicode hyphen variants (e.g. U+2011) while preserving U+2212 minus and Hindi shaping."""
    return (
        str(text or "")
        .replace("\u2011", "-")
        .replace("\u2010", "-")
        .replace("\u200b", "")
        .replace("\ufeff", "")
    )


def fit_text_lines(d, text, max_w, font, max_lines=2):
    """Measure text bounding box via textlength and wrap cleanly without mid-word clipping."""
    words = normalize_render_text(text).split()
    lines, cur = [], []
    for w in words:
        cand = " ".join(cur + [w])
        if d.textlength(cand, font=font) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(" ".join(cur))
    return lines or [""]

def fit_text_word(d, text, max_w, font):
    """Trim at word boundaries using pixel width measurement (never cuts mid-word)."""
    words = normalize_render_text(text).split()
    if not words:
        return ""
    cur = []
    for w in words:
        cand = " ".join(cur + [w])
        if d.textlength(cand, font=font) <= max_w or not cur:
            cur.append(w)
        else:
            break
    return " ".join(cur)

async def generate_hindi_voice_and_english_subs(sid, voice_name, phrases, ass_path, out_voice_wav, srt_path=None):
    temp_files = []
    phrase_timings = []
    concat_txt = f"{OUT_DIR}/{sid}_vconcat.txt"
    t_cursor = 0.0

    tts_provider = os.environ.get("TFE_TTS_PROVIDER", "indicf5").strip().lower()
    indicf5_nfe = int(os.environ.get("TFE_INDICF5_NFE", "8"))
    require_commercial_voice = os.environ.get("TFE_ALLOW_NON_COMMERCIAL_REF", "").strip() != "1"
    recovered_seg_wavs = None
    if tts_provider == "indicf5" and os.environ.get("TFE_SEGMENT_RECOVERY", "1").strip() == "1":
        from segment_narration_recovery import synthesize_and_recover_segments
        seg_texts = [clean_for_hindi_tts(p.get("tts_hi") or p["hi"]) for p in phrases]
        rec_dir = os.path.join(OUT_DIR, f"{sid}_seg_recovery")
        rec_out = os.path.join(OUT_DIR, f"{sid}_seg_recovery_full.wav")
        rec_res = synthesize_and_recover_segments(
            seg_texts, rec_dir, rec_out, nfe_step=indicf5_nfe,
            require_commercial=require_commercial_voice, validate_full_after_assembly=False,
        )
        if rec_res.get("passed"):
            recovered_seg_wavs = [s["wav_path"] for s in rec_res["segments"]]

    for idx, p in enumerate(phrases):
        raw_mp3 = f"{OUT_DIR}/{sid}_seg_{idx}.mp3"
        raw_wav = f"{OUT_DIR}/{sid}_seg_{idx}_raw.wav"
        trim_wav = f"{OUT_DIR}/{sid}_seg_{idx}.wav"
        speech_txt = clean_for_hindi_tts(p.get("tts_hi") or p["hi"])
        if tts_provider == "indicf5":
            if recovered_seg_wavs and idx < len(recovered_seg_wavs) and os.path.exists(recovered_seg_wavs[idx]):
                import shutil as _shutil
                _shutil.copy2(recovered_seg_wavs[idx], raw_wav)
            else:
                from indic_audio_models import synthesize_hindi_wav
                synthesize_hindi_wav(
                    speech_txt,
                    raw_wav,
                    nfe_step=indicf5_nfe,
                    require_commercial=require_commercial_voice,
                )
            src_audio = raw_wav
        elif tts_provider == "edge_tts":
            saved = False
            last_err = None
            has_nums = bool(re.search(r"\d", p["hi"]))
            tts_rate = "+0%" if has_nums else "+6%"
            for v_try in (voice_name, voice_name, "hi-IN-SwaraNeural", "hi-IN-MadhurNeural"):
                try:
                    c = edge_tts.Communicate(speech_txt, v_try, rate=tts_rate)
                    await c.save(raw_mp3)
                    if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 0:
                        saved = True
                        break
                except Exception as exc:
                    last_err = exc
                    await asyncio.sleep(0.8)
            if not saved:
                raise last_err or RuntimeError("edge-tts failed for all fallback voices")
            src_audio = raw_mp3
        else:
            raise RuntimeError(f"Unsupported TFE_TTS_PROVIDER: {tts_provider}")

        subprocess.run([
            FFMPEG, "-y", "-i", src_audio,
            "-af", "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-48dB,areverse,silenceremove=start_periods=1:start_silence=0.14:start_threshold=-48dB,areverse",
            "-ar", str(SR), "-ac", "1", trim_wav
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        dur = get_audio_duration(trim_wav)
        if dur < 0.4:
            subprocess.run([FFMPEG, "-y", "-i", src_audio, "-ar", str(SR), "-ac", "1", trim_wav], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = get_audio_duration(trim_wav)
        if os.path.exists(raw_wav):
            try:
                os.remove(raw_wav)
            except Exception:
                pass

        # Punctuation-aware pause after each phrase
        pause_sec = compute_punctuation_pause(p["hi"]) if idx < len(phrases) - 1 else 0.0
        pause_wav = f"{OUT_DIR}/{sid}_pause_{idx}.wav"
        if pause_sec > 0:
            with wave.open(pause_wav, "w") as pw:
                pw.setnchannels(1); pw.setsampwidth(2); pw.setframerate(SR)
                pw.writeframes(np.zeros(int(SR * pause_sec), dtype=np.int16).tobytes())
        else:
            pause_wav = None

        # Semantic phrase-level English caption segments (3-6 words, max 4.2s per cue, max 2 lines)
        raw_segs = p.get("en_segments") or [p["en"]]
        segs = []
        for rs in raw_segs:
            words_rs = rs.split()
            if len(words_rs) > 6:
                mid = len(words_rs) // 2
                segs.append(" ".join(words_rs[:mid]))
                segs.append(" ".join(words_rs[mid:]))
            else:
                segs.append(rs)
        # Ensure no cue exceeds 4.0s or overflows 2 lines of 840px width
        _cap_d = ImageDraw.Draw(Image.new("RGB", (1080, 200)))
        while segs and (
            ((dur / len(segs)) > 4.0 and any(len(s.split()) >= 3 for s in segs))
            or any(len(" ".join(fit_text_lines(_cap_d, s, 760, F["h2"], max_lines=2)).split()) < len(s.split()) and len(s.split()) >= 2 for s in segs)
        ):
            new_segs = []
            for s in segs:
                ws = s.split()
                wrapped = fit_text_lines(_cap_d, s, 760, F["h2"], max_lines=2)
                too_wide = len(" ".join(wrapped).split()) < len(ws)
                if len(ws) >= 2 and (too_wide or (len(ws) >= 3 and (dur / len(segs)) > 4.0)):
                    m = len(ws) // 2
                    new_segs.extend([" ".join(ws[:m]), " ".join(ws[m:])])
                else:
                    new_segs.append(s)
            if len(new_segs) == len(segs):
                break
            segs = new_segs

        seg_dur = dur / max(1, len(segs))
        seg_items = []
        for si, stxt in enumerate(segs):
            seg_items.append({
                "start": t_cursor + si * seg_dur,
                "end": t_cursor + (si + 1) * seg_dur,
                "text": stxt,
            })

        phrase_timings.append({
            "sentence_id": idx, "start": round(t_cursor, 3), "end": round(t_cursor + dur, 3), "dur": round(dur, 3),
            "en": p["en"], "hi": p["hi"], "tts_hi": speech_txt, "segments": seg_items, "scene": p["scene"]
        })
        t_cursor += dur + pause_sec
        temp_files.append((raw_mp3, trim_wav, pause_wav))

    with open(concat_txt, "w", encoding="utf-8") as cf:
        for _, tw, pw in temp_files:
            cf.write(f"file '{os.path.abspath(tw).replace(chr(92), '/')}'\n")
            if pw:
                cf.write(f"file '{os.path.abspath(pw).replace(chr(92), '/')}'\n")
        tail_sil_wav = f"{OUT_DIR}/{sid}_tail_sil.wav"
        subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.35", "-acodec", "pcm_s16le", tail_sil_wav], capture_output=True)
        if os.path.exists(tail_sil_wav):
            cf.write(f"file '{os.path.abspath(tail_sil_wav).replace(chr(92), '/')}'\n")

    c_res = subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c:a", "pcm_s16le", out_voice_wav], capture_output=True, text=True)
    if c_res.returncode != 0 or not os.path.exists(out_voice_wav):
        raise RuntimeError(f"Voice concat failed ({c_res.returncode}): {c_res.stderr[-300:]}")

    seg_meta_path = f"{OUT_DIR}/{sid}_clean_segments.json"
    with open(seg_meta_path, "w", encoding="utf-8") as smf:
        json.dump(
            [{"sentence_id": pt["sentence_id"], "start": pt["start"], "end": pt["end"], "dur": pt["dur"], "hi": pt["hi"], "tts_hi": pt["tts_hi"]} for pt in phrase_timings],
            smf, indent=2, ensure_ascii=False,
        )

    for rm, tw, pw in temp_files:
        for f in (rm, tw, pw):
            if f and os.path.exists(f): os.remove(f)
    if os.path.exists(f"{OUT_DIR}/{sid}_tail_sil.wav"): os.remove(f"{OUT_DIR}/{sid}_tail_sil.wav")
    if os.path.exists(concat_txt): os.remove(concat_txt)
    if tts_provider == "indicf5":
        from indic_audio_models import unload_indicf5_tts
        unload_indicf5_tts()

    if srt_path:
        _srt_d = ImageDraw.Draw(Image.new("RGB", (1080, 200)))
        srt_lines = []
        idx_srt = 1
        for pt in phrase_timings:
            for seg in pt["segments"]:
                wrapped_cue = "\n".join(fit_text_lines(_srt_d, seg["text"], 760, F["h2"], max_lines=2)) or seg["text"]
                srt_lines.append(f"{idx_srt}\n{format_srt_time(seg['start'])} --> {format_srt_time(seg['end'])}\n{wrapped_cue}\n")
                idx_srt += 1
        with open(srt_path, "w", encoding="utf-8") as sf:
            sf.write("\n".join(srt_lines))

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,58,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,8,4,2,85,85,400,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for pt in phrase_timings:
        words = pt["en"].upper().split()
        chunks = [words[i:i+2] for i in range(0, len(words), 2)]
        weights = [sum(len(w) + 2 for w in ch) for ch in chunks]
        total_w = max(1, sum(weights))
        cur = pt["start"]
        for c_i, ch in enumerate(chunks):
            c_dur = pt["dur"] * (weights[c_i] / total_w)
            s_t, e_t = cur, min(pt["end"], cur + c_dur)
            cur = e_t
            styled = [r"{\c&H0000FFFF}" + w + r"{\c&H00FFFFFF}" if wi == len(ch) - 1 else w for wi, w in enumerate(ch)]
            events.append(f"Dialogue: 0,{format_ass_time(s_t)},{format_ass_time(e_t)},Default,,0,0,0,,{' '.join(styled)}")

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))

    scene_starts = {}
    for pt in phrase_timings:
        if pt["scene"] not in scene_starts:
            scene_starts[pt["scene"]] = pt["start"]

    return t_cursor, scene_starts, phrase_timings

def build_sfx_track(total_dur, transition_times, out_wav):
    n_samples = int(total_dur * SR) + SR
    audio = np.zeros(n_samples, dtype=np.float32)
    for tt in transition_times:
        if tt <= 0.05: continue
        idx0 = int(tt * SR)
        dur_w = 0.28
        nw = int(dur_w * SR)
        if idx0 + nw < n_samples:
            tw = np.linspace(0, dur_w, nw)
            env = np.sin(np.pi * tw / dur_w) ** 1.5
            audio[idx0:idx0+nw] += (0.20 * np.sin(2 * np.pi * (140 + 420 * (tw / dur_w)) * tw) * env +
                                    0.18 * np.sin(2 * np.pi * 660 * tw) * np.exp(-28 * tw))
    audio = np.clip(audio[:int(total_dur * SR)], -0.95, 0.95)
    with wave.open(out_wav, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())

def draw_template_background(d, t_global, th):
    style = th["bg_style"]
    if style == "grid":
        oy = int((t_global * 38) % 90)
        ox = int((t_global * 18) % 90)
        for gx in range(-90 + ox, W + 90, 90):
            d.line([(gx, 0), (gx, H)], fill=th["grid"], width=1)
        for gy in range(-90 + oy, H + 90, 90):
            d.line([(0, gy), (W, gy)], fill=th["grid"], width=1)
    elif style == "dots":
        oy = int((t_global * 28) % 80)
        for gx in range(40, W, 80):
            for gy in range(-80 + oy, H + 80, 80):
                d.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=th["grid"])
    elif style == "waves":
        for row in range(6):
            y_base = 280 + row * 280
            pts = [(x, y_base + int(45 * math.sin(x * 0.008 + t_global * 1.4 + row))) for x in range(0, W + 40, 40)]
            d.line(pts, fill=th["grid"], width=3)
    elif style == "stripes":
        shift = int((t_global * 45) % 140)
        for k in range(-H, W + H, 140):
            d.line([(k + shift, 0), (k + shift - 400, H)], fill=th["grid"], width=2)
    elif style == "hex":
        oy = int((t_global * 22) % 120)
        for cx in range(90, W, 180):
            for cy in range(-120 + oy, H + 120, 120):
                pts = [(cx + 45 * math.cos(math.radians(a * 60)), cy + 45 * math.sin(math.radians(a * 60))) for a in range(6)]
                d.polygon(pts, outline=th["grid"], width=2)
    elif style == "aurora":
        for k in range(4):
            y_off = int(120 * math.sin(t_global * 0.8 + k))
            d.arc([-200, 300 + k * 280 + y_off, W + 200, 1100 + k * 280 + y_off], 190, 350, fill=th["grid"], width=12)
    elif style == "rings":
        cx, cy = W // 2, H // 2
        for k in range(6):
            r = int(((t_global * 60 + k * 140) % 840) + 60)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=th["grid"], width=3)
    elif style == "rain":
        for k in range(18):
            rx = 30 + k * 60
            ry = int((t_global * (180 + (k % 5) * 40) + k * 130) % (H + 200)) - 150
            d.line([(rx, ry), (rx, ry + 95)], fill=th["grid"], width=3)
    elif style == "cross":
        oy = int((t_global * 25) % 100)
        for gx in range(60, W, 120):
            for gy in range(-100 + oy, H + 100, 100):
                d.line([(gx - 12, gy), (gx + 12, gy)], fill=th["grid"], width=2)
                d.line([(gx, gy - 12), (gx, gy + 12)], fill=th["grid"], width=2)
    elif style == "diamonds":
        oy = int((t_global * 30) % 140)
        for cx in range(70, W, 140):
            for cy in range(-140 + oy, H + 140, 140):
                d.polygon([(cx, cy - 35), (cx + 35, cy), (cx, cy + 35), (cx - 35, cy)], outline=th["grid"], width=2)
    elif style == "bars":
        for k in range(12):
            bx = 45 + k * 88
            bh = int(180 + 130 * math.sin(t_global * 2.5 + k * 0.7))
            d.rectangle([bx, H - bh, bx + 38, H], fill=th["grid"])
    elif style == "bubbles":
        for k in range(10):
            bx = 80 + k * 100
            by = int(H - ((t_global * (55 + (k % 4) * 18) + k * 190) % (H + 120)))
            br = 20 + (k % 4) * 12
            d.ellipse([bx - br, by - br, bx + br, by + br], outline=th["grid"], width=3)
    elif style == "circuit":
        for k in range(7):
            cy = 220 + k * 240
            dx = int((t_global * 50 + k * 90) % W)
            d.line([(0, cy), (dx, cy), (dx + 60, cy + 60), (W, cy + 60)], fill=th["grid"], width=3)
    elif style == "stars":
        for k in range(28):
            sx = (k * 173 + 50) % W
            sy = int((k * 293 + t_global * (15 + (k % 3) * 12)) % H)
            r = 2 + (k % 3)
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=th["grid"])
    elif style == "radar":
        cx, cy = W // 2, 720
        for r in (180, 340, 500):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=th["grid"], width=2)
        ang = math.radians((t_global * 45) % 360)
        d.line([(cx, cy), (cx + int(500 * math.cos(ang)), cy + int(500 * math.sin(ang)))], fill=th["grid"], width=4)
    elif style == "hex":
        oy = int((t_global * 25) % 120)
        for hx in range(90, W, 180):
            for hy in range(-120 + oy, H + 120, 120):
                pts = [(hx + int(48 * math.cos(math.radians(60 * k))), hy + int(48 * math.sin(math.radians(60 * k)))) for k in range(6)]
                d.polygon(pts, outline=th["grid"], width=2)
    elif style == "helix":
        for k in range(26):
            y = int((k * 75 + t_global * 45) % H)
            x1 = int(W // 2 + 280 * math.sin(t_global * 2.2 + k * 0.45))
            x2 = int(W // 2 - 280 * math.sin(t_global * 2.2 + k * 0.45))
            d.line([(x1, y), (x2, y)], fill=th["grid"], width=2)
            d.ellipse([x1 - 7, y - 7, x1 + 7, y + 7], fill=th["grid"])
            d.ellipse([x2 - 7, y - 7, x2 + 7, y + 7], fill=th["grid"])
    elif style == "scan":
        sy = int((t_global * 180) % H)
        for gy in range(0, H, 60):
            d.line([(0, gy), (W, gy)], fill=th["grid"], width=1)
        d.rectangle([0, max(0, sy - 14), W, min(H, sy + 14)], fill=th["grid"])
    elif style == "orbit":
        cx, cy = W // 2, 740
        for rx, ry in [(340, 140), (460, 220)]:
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=th["grid"], width=2)
            ang = t_global * (1.2 if rx == 340 else -0.8)
            nx, ny = int(cx + rx * math.cos(ang)), int(cy + ry * math.sin(ang))
            d.ellipse([nx - 10, ny - 10, nx + 10, ny + 10], fill=th["accent"])
    elif style == "mesh":
        pts = [(int((k * 230 + 90 + 40 * math.sin(t_global + k)) % W), int((k * 310 + 120 + 40 * math.cos(t_global + k)) % H)) for k in range(10)]
        for i in range(len(pts) - 1):
            d.line([pts[i], pts[i + 1]], fill=th["grid"], width=2)
            d.ellipse([pts[i][0] - 6, pts[i][1] - 6, pts[i][0] + 6, pts[i][1] + 6], fill=th["grid"])
    elif style == "pulse_grid":
        for gx in range(90, W, 160):
            d.line([(gx, 0), (gx, H)], fill=th["grid"], width=2)
        for gy in range(120, H, 160):
            d.line([(0, gy), (W, gy)], fill=th["grid"], width=2)
        pr = 8 + int(6 * abs(math.sin(t_global * 3.0)))
        for gx in range(90, W, 320):
            for gy in range(120, H, 320):
                d.ellipse([gx - pr, gy - pr, gx + pr, gy + pr], fill=th["grid"])
    elif style == "meteors":
        for k in range(12):
            mx0 = int((k * 160 + t_global * (210 + (k % 3) * 60)) % (W + 300)) - 150
            my0 = int((k * 240 + t_global * (260 + (k % 4) * 50)) % (H + 300)) - 150
            d.line([(mx0, my0), (mx0 + 75, my0 + 95)], fill=th["grid"], width=4)
    elif style == "spectrum":
        for k in range(18):
            bx = 30 + k * 58
            bh = int(120 + 110 * abs(math.sin(t_global * 3.2 + k * 0.5)))
            d.rounded_rectangle([bx, H - bh, bx + 32, H], radius=8, fill=th["grid"])

    if style != "minimal":
        for i in range(5):
            px = int((200 * i + 100 + 50 * math.sin(t_global * 0.7 + i)) % W)
            py = int((340 * i + 180 - t_global * (22 + 5 * i)) % H)
            r = 5 + (i % 3) * 3
            d.ellipse([px - r, py - r, px + r, py + r], fill=th["accent"])

def draw_scene_frame(t_global, scene_starts, spec):
    tpl_name = spec.get("template", "CYBER_GRID")
    th = TEMPLATES.get(tpl_name, TEMPLATES["CYBER_GRID"])
    img = Image.new("RGB", (W, H), th["bg"])
    d = ImageDraw.Draw(img)
    draw_template_background(d, t_global, th)

    active = 0
    for sc in sorted(scene_starts.keys()):
        if t_global >= scene_starts[sc]:
            active = sc
    lt = t_global - scene_starts.get(active, 0.0)
    sc_cfg = spec["scenes"][min(active, len(spec["scenes"]) - 1)]

    # Top pill + Date Badge (alternate left/right or stacked depending on template)
    date_lbl = spec.get("date_label") or datetime.now().strftime("%b %d, %Y").upper()
    if tpl_name in ("EDITORIAL_CARDS", "MINIMAL_DARK"):
        d.rounded_rectangle([140, 215, 440, 275], radius=16, fill=(20, 28, 48), outline=(250, 204, 21), width=2)
        d.text((290, 245), date_lbl[:16], font=F["tag"], fill="#FDE047", anchor="mm")
        d.rounded_rectangle([460, 215, 940, 275], radius=16, fill=th["pill"], outline=(255, 255, 255), width=2)
        d.text((700, 245), sc_cfg["pill"][:24], font=F["tag"], fill="#FFFFFF", anchor="mm")
    else:
        d.rounded_rectangle([140, 215, 620, 275], radius=30, fill=th["pill"], outline=(255, 255, 255), width=2)
        d.text((380, 245), sc_cfg["pill"][:24], font=F["tag"], fill="#0D0D0D" if tpl_name == "UNMACHINE_GOLD" else "#FFFFFF", anchor="mm")
        d.rounded_rectangle([640, 215, 940, 275], radius=30, fill=(20, 28, 48), outline=(250, 204, 21), width=2)
        d.text((790, 245), date_lbl[:16], font=F["tag"], fill="#FDE047", anchor="mm")

    hd_raw = sc_cfg.get("heading", "")
    hd_font = F["h2"] if d.textlength(hd_raw, font=F["h2"]) <= 880 else F["h3"]
    hd_lines = fit_text_lines(d, hd_raw, 880, hd_font, max_lines=2)
    for hi_idx, hln in enumerate(hd_lines):
        d.text((540, 338 + hi_idx * 44), hln, font=hd_font, fill=th["text"], anchor="mm")
    total_sc = max(1, len(spec["scenes"]))
    d.text((940, 295), f"{active + 1:02d} / {total_sc:02d}", font=F["small"], fill="#FACC15", anchor="rm")

    stype = sc_cfg["type"]
    gold = (250, 204, 21)

    if stype == "HEADLINE_CARD":
        cx, cy = 540, 680
        p = ease_out_cubic(lt / 1.0)
        for rad, spd in [(220, 30), (165, -45)]:
            r = int(rad * p)
            for k in range(8):
                a = k * 45 + t_global * spd
                d.arc([cx - r, cy - r, cx + r, cy + r], a, a + 24, fill=th["accent"], width=7)
        d.ellipse([cx - 115, cy - 115, cx + 115, cy + 115], fill=th["pill"], outline=gold, width=6)
        d.text((cx, cy), sc_cfg["center_stat"][:10], font=F["title"], fill="#FDE047", anchor="mm")
        d.rounded_rectangle([120, 960, 960, 1180], radius=24, fill=th["card"], outline=th["accent"], width=4)
        d.text((540, 1035), sc_cfg["sub_line_1"][:34], font=F["h3"], fill="#FFFFFF", anchor="mm")
        d.text((540, 1110), sc_cfg["sub_line_2"][:38], font=F["body"], fill=th["sub"], anchor="mm")

    elif stype == "BAR_CHART":
        bars = sc_cfg["bars"][:3]
        for i, b in enumerate(bars):
            y0 = 460 + i * 240
            prog = ease_out_cubic((lt - i * 0.65) / 0.9)
            d.text((140, y0), b["label"][:30], font=F["h3"], fill="#E2E8F0", anchor="lm")
            d.rounded_rectangle([140, y0 + 35, 940, y0 + 120], radius=16, fill=th["card"], outline=th["grid"], width=2)
            if prog > 0:
                bw = max(50, int(780 * float(b["ratio"]) * prog))
                col = tuple(b.get("color", list(th["accent"])))
                d.rounded_rectangle([140, y0 + 35, 140 + bw, y0 + 120], radius=16, fill=col)
                if prog > 0.55:
                    vtxt = b["value_text"][:16]
                    if bw > 440:
                        d.text((140 + bw - 22, y0 + 78), vtxt, font=F["h3"], fill="#0D0D0D", anchor="rm")
                    else:
                        d.text((160 + bw, y0 + 78), vtxt, font=F["h3"], fill="#FFFFFF", anchor="lm")

    elif stype == "VERTICAL_BARS":
        cols = sc_cfg.get("cols", [])[:3]
        base_y, max_h = 1040, 480
        for gy in range(base_y - max_h, base_y, 120):
            d.line([(130, gy), (950, gy)], fill=th["grid"], width=2)
        d.line([(120, base_y), (960, base_y)], fill="#94A3B8", width=4)
        n = max(1, len(cols))
        bw = 180 if n == 2 else 145
        spacing = 320 if n == 2 else 250
        start_cx = 540 - ((n - 1) * spacing) // 2
        for i, c in enumerate(cols):
            cx = start_cx + i * spacing
            p = ease_out_cubic((lt - i * 0.35) / 0.85)
            h = max(24, int(max_h * float(c.get("ratio", 0.7)) * p))
            col = tuple(c.get("color", [250, 204, 21] if i == n - 1 else [226, 232, 240]))
            d.rounded_rectangle([cx - bw // 2, base_y - h, cx + bw // 2, base_y], radius=16, fill=col)
            if p > 0.5:
                d.text((cx, base_y - h - 38), str(c.get("val", ""))[:14], font=F["h3"], fill="#FACC15" if i == n - 1 else "#FFFFFF", anchor="mm")
            d.text((cx, base_y + 42), str(c.get("label", ""))[:14], font=F["tag"], fill="#CBD5E1", anchor="mm")
        if sc_cfg.get("bottom_text"):
            d.rounded_rectangle([140, 1135, 940, 1225], radius=18, fill=th["card"], outline=gold, width=3)
            d.text((540, 1180), sc_cfg["bottom_text"][:34], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "TIMELINE":
        steps = sc_cfg["steps"][:3]
        for i, st in enumerate(steps):
            y0 = 430 + i * 255
            p = ease_out_cubic((lt - i * 0.6) / 0.7)
            if p > 0:
                col = tuple(st.get("color", list(th["accent"])))
                d.rounded_rectangle([140, y0, 940, y0 + 175], radius=24, fill=th["card"], outline=col, width=5)
                d.text((540, y0 + 55), st["title"][:30], font=F["h3"], fill=col, anchor="mm")
                d.text((540, y0 + 118), st["desc"][:36], font=F["body"], fill="#FFFFFF", anchor="mm")
                if i < len(steps) - 1:
                    d.line([(540, y0 + 180), (540, y0 + 245)], fill="#FFFFFF", width=5)

    elif stype == "COMPARISON":
        left, right = sc_cfg["left"], sc_cfg["right"]
        d.rounded_rectangle([90, 440, 510, 1080], radius=26, fill=(40, 22, 30), outline=(239, 68, 68), width=5)
        d.text((300, 525), left["title"][:16], font=F["h2"], fill="#FCA5A5", anchor="mm")
        for idx, pt in enumerate(left["points"][:3]):
            d.text((300, 650 + idx * 110), pt[:20], font=F["body"], fill="#E2E8F0", anchor="mm")

        d.rounded_rectangle([570, 440, 990, 1080], radius=26, fill=(14, 46, 38), outline=(16, 185, 129), width=6)
        d.text((780, 525), right["title"][:16], font=F["h2"], fill="#34D399", anchor="mm")
        for idx, pt in enumerate(right["points"][:3]):
            d.text((780, 650 + idx * 110), pt[:20], font=F["body"], fill="#ECFDF5", anchor="mm")

    elif stype in ("DONUT_STAT", "RING_GAUGE"):
        cx, cy = 540, 720
        pct = float(sc_cfg.get("percent", sc_cfg.get("pct", 85)))
        if pct < 0 or pct > 100:
            # Never clamp >100% or negative percentages to 99%; render as clean Metric Card
            d.rounded_rectangle([120, 480, 960, 1090], radius=28, fill=th["card"], outline=gold, width=5)
            val_txt = str(sc_cfg.get("center_label") or f"{pct:g}%")
            v_font = F["huge"] if d.textlength(val_txt, font=F["huge"]) <= 760 else F["title"]
            d.text((cx, 660), val_txt, font=v_font, fill="#FDE047", anchor="mm")
            d.text((cx, 770), sc_cfg.get("sub_label", "VERIFIED FIGURE")[:28], font=F["h3"], fill="#FFFFFF", anchor="mm")
            ctx_lines = fit_text_lines(d, sc_cfg.get("bottom_text", "VERIFIED METRIC"), 760, F["body"], max_lines=2)
            for ci, cln in enumerate(ctx_lines):
                d.text((cx, 910 + ci * 42), cln, font=F["body"], fill=th["sub"], anchor="mm")
        else:
            prog = ease_out_cubic(lt / 2.4)
            d.ellipse([cx - 240, cy - 240, cx + 240, cy + 240], fill=th["card"], outline=th["grid"], width=24)
            d.arc([cx - 240, cy - 240, cx + 240, cy + 240], -90, -90 + int(360 * (pct / 100.0) * prog), fill=th["accent"], width=24)
            disp_lbl = sc_cfg.get("center_label") if prog > 0.95 else f"{int(pct * prog)}%"
            d.text((cx, cy - 20), disp_lbl or f"{int(pct * prog)}%", font=F["huge"], fill="#FDE047", anchor="mm")
            d.text((cx, cy + 90), sc_cfg.get("sub_label", "VERIFIED SHARE")[:22], font=F["h3"], fill="#FFFFFF", anchor="mm")
            d.rounded_rectangle([140, 1050, 940, 1200], radius=22, fill=th["card"], outline=th["accent"], width=4)
            blines = fit_text_lines(d, sc_cfg.get("bottom_text", "VERIFIED METRIC"), 740, F["h3"], max_lines=2)
            for bi, bln in enumerate(blines):
                d.text((540, 1102 + bi * 42), bln, font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "METRIC_CARD":
        d.rounded_rectangle([110, 475, 970, 1120], radius=28, fill=th["card"], outline=gold, width=5)
        val_txt = str(sc_cfg.get("metric_value", "VERIFIED"))
        v_font = F["huge"] if d.textlength(val_txt, font=F["huge"]) <= 780 else F["title"]
        d.text((540, 640), val_txt, font=v_font, fill="#FDE047", anchor="mm")
        d.text((540, 745), str(sc_cfg.get("metric_label", "VERIFIED FIGURE"))[:28], font=F["tag"], fill=th["sub"], anchor="mm")
        d.line([(200, 790), (880, 790)], fill=th["grid"], width=3)
        clines = fit_text_lines(d, sc_cfg.get("context_line", sc_cfg["heading"]), 780, F["h3"], max_lines=3)
        for ci, cln in enumerate(clines):
            d.text((540, 860 + ci * 46), cln, font=F["h3"], fill="#FFFFFF", anchor="mm")
        d.text((540, 1055), f"Source: {sc_cfg.get('source', 'Verified')}", font=F["small"], fill="#9CA3AF", anchor="mm")

    elif stype == "EDITORIAL_CARD":
        p = ease_out_cubic(lt / 0.8)
        d.text((170, 505), str(sc_cfg.get("num", "01"))[:3], font=F["huge"], fill=th["grid"], anchor="mm")
        d.text((540, 505), str(sc_cfg.get("title", "WHAT HAPPENED"))[:24], font=F["title"], fill="#FFFFFF", anchor="mm")
        d.line([(200, 570), (880, 570)], fill=gold, width=5)
        for idx, row in enumerate(sc_cfg.get("rows", [])[:3]):
            ry = 615 + idx * 145
            if p > idx * 0.2:
                d.rounded_rectangle([105, ry, 975, ry + 120], radius=18, fill=th["card"], outline=th["grid"], width=3)
                d.text((140, ry + 60), str(row.get("k", ""))[:12], font=F["tag"], fill="#9CA3AF", anchor="lm")
                v_txt = str(row.get("v", ""))
                v_lines = fit_text_lines(d, v_txt, 580, F["body"], max_lines=2)
                for vi, vln in enumerate(v_lines):
                    d.text((940, ry + (42 if len(v_lines) == 2 else 60) + vi * 36), vln, font=F["body"], fill="#FACC15" if idx == 0 else "#FFFFFF", anchor="rm")
        if sc_cfg.get("footer"):
            d.rounded_rectangle([130, 1065, 950, 1185], radius=18, fill=th["card"], outline=th["accent"], width=3)
            flines = fit_text_lines(d, sc_cfg["footer"], 760, F["body"], max_lines=2)
            for fi, fln in enumerate(flines):
                d.text((540, 1105 + fi * 38), fln, font=F["body"], fill="#FFFFFF", anchor="mm")

    elif stype == "WHY_IT_MATTERS":
        d.rounded_rectangle([105, 470, 975, 810], radius=24, fill=th["card"], outline=th["accent"], width=4)
        d.text((150, 525), str(sc_cfg.get("top_label", "KEY CONTEXT"))[:24], font=F["tag"], fill=gold, anchor="lm")
        tlines = fit_text_lines(d, sc_cfg.get("top_text", ""), 800, F["h3"], max_lines=4)
        for ti, tln in enumerate(tlines):
            d.text((150, 595 + ti * 46), tln, font=F["h3"], fill="#FFFFFF", anchor="lm")
        d.rounded_rectangle([105, 850, 975, 1110], radius=24, fill=th["card"], outline=gold, width=4)
        d.text((150, 905), str(sc_cfg.get("bottom_label", "SOURCE & IMPACT"))[:24], font=F["tag"], fill=(52, 211, 153), anchor="lm")
        blines = fit_text_lines(d, sc_cfg.get("bottom_text", ""), 800, F["h3"], max_lines=2)
        for bi, bln in enumerate(blines):
            d.text((150, 975 + bi * 46), bln, font=F["h3"], fill="#FFFFFF", anchor="lm")

    elif stype == "LINE_CURVE":
        ox, oy, gw, gh = 150, 1020, 780, 500
        d.line([(ox, oy - gh), (ox, oy), (ox + gw, oy)], fill="#94A3B8", width=5)
        for gy in range(oy - gh, oy, 125):
            d.line([(ox, gy), (ox + gw, gy)], fill=th["grid"], width=2)
        prog = ease_out_cubic(lt / 2.4)
        steps = max(2, int(50 * prog))
        pts = [(int(ox + (s / 49.0) * gw), int(oy - ((s / 49.0) ** 1.7) * (gh - 50))) for s in range(steps)]
        if len(pts) >= 2:
            d.line(pts, fill=gold, width=12)
            ex, ey = pts[-1]
            d.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], fill=gold, outline="#FFFFFF", width=4)
        x_labels = sc_cfg.get("x_labels", ["START", "MID", "NOW"])[:3]
        for xi, xl in enumerate(x_labels):
            d.text((ox + int(xi * gw / 2), oy + 42), str(xl)[:12], font=F["small"], fill="#9CA3AF", anchor="mm")
        d.rounded_rectangle([160, 1115, 920, 1215], radius=20, fill=th["card"], outline=gold, width=3)
        d.text((540, 1165), sc_cfg.get("bottom_text", "RAPID GROWTH TRAJECTORY")[:34], font=F["h3"], fill="#FDE047", anchor="mm")

    elif stype == "SPEC_TABLE":
        num_wm = sc_cfg.get("watermark", f"{active + 1:02d}")[:3]
        d.text((220, 520), num_wm, font=F["huge"], fill=th["grid"], anchor="mm")
        d.text((540, 520), sc_cfg.get("hero", sc_cfg["heading"])[:22], font=F["title"], fill="#FFFFFF", anchor="mm")
        d.line([(260, 585), (820, 585)], fill=gold, width=5)
        rows = sc_cfg.get("rows", [])[:3]
        for idx, row in enumerate(rows):
            ry = 650 + idx * 145
            p = ease_out_cubic((lt - idx * 0.35) / 0.5)
            if p > 0:
                d.rounded_rectangle([110, ry, 970, ry + 115], radius=18, fill=th["card"], outline=th["grid"], width=3)
                d.text((150, ry + 58), fit_text_word(d, str(row.get("k", "")), 220, F["tag"]), font=F["tag"], fill="#9CA3AF", anchor="lm")
                d.text((935, ry + 58), fit_text_word(d, str(row.get("v", "")), 520, F["h3"]), font=F["h3"], fill="#FFFFFF" if idx != 1 else "#FACC15", anchor="rm")
        badge = sc_cfg.get("badge", "")
        if badge:
            d.rounded_rectangle([300, 1110, 780, 1185], radius=20, fill=gold)
            d.text((540, 1148), fit_text_word(d, badge, 440, F["h3"]), font=F["h3"], fill="#0D0D0D", anchor="mm")

    elif stype == "GRID_2X2":
        cards = sc_cfg.get("cards", [])[:4]
        coords = [(100, 460), (560, 460), (100, 790), (560, 790)]
        for idx, card in enumerate(cards):
            cx0, cy0 = coords[idx]
            p = ease_out_cubic((lt - idx * 0.3) / 0.5)
            if p > 0:
                out_col = gold if idx == 0 else th["accent"]
                d.rounded_rectangle([cx0, cy0, cx0 + 420, cy0 + 280], radius=22, fill=th["card"], outline=out_col, width=4)
                d.text((cx0 + 210, cy0 + 95), str(card.get("title", ""))[:16], font=F["h2"], fill="#FFFFFF", anchor="mm")
                d.text((cx0 + 210, cy0 + 185), str(card.get("sub", ""))[:24], font=F["small"], fill="#9CA3AF", anchor="mm")

    elif stype == "WAVEFORM_STAT":
        num_bars = 24
        bar_w = 18
        gap = 14
        start_x = 540 - (num_bars * (bar_w + gap)) // 2
        for bi in range(num_bars):
            amp = 55 + 145 * abs(math.sin(t_global * 4.5 + bi * 0.55)) * abs(math.cos(bi * 0.28 + t_global * 1.4))
            bx = start_x + bi * (bar_w + gap)
            d.rounded_rectangle([bx, int(690 - amp), bx + bar_w, int(690 + amp)], radius=8, fill=gold)
        stat_txt = sc_cfg.get("stat_badge", "LIVE 2026")[:18]
        d.rounded_rectangle([310, 910, 770, 1005], radius=24, fill=gold)
        d.text((540, 958), stat_txt, font=F["h2"], fill="#0D0D0D", anchor="mm")
        d.rounded_rectangle([120, 1055, 960, 1200], radius=20, fill=th["card"], outline=th["grid"], width=3)
        d.text((540, 1128), sc_cfg.get("bottom_text", "VERIFIED DAILY BRIEF")[:34], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "STEP_CARDS":
        bar_prog = ease_out_cubic(lt / 1.5)
        d.rounded_rectangle([120, 415, 960, 435], radius=10, fill=th["card"])
        d.rounded_rectangle([120, 415, int(120 + 840 * bar_prog), 435], radius=10, fill=gold)
        items = sc_cfg.get("items", [])[:3]
        for idx, it in enumerate(items):
            p = ease_out_cubic((lt - idx * 0.45) / 0.55)
            if p > 0:
                x_off = int((1.0 - p) * 240)
                ry = 485 + idx * 235
                d.rounded_rectangle([110 + x_off, ry, 970 + x_off, ry + 185], radius=22, fill=th["card"], outline=th["accent"] if idx != 0 else gold, width=4)
                d.rounded_rectangle([140 + x_off, ry + 45, 235 + x_off, ry + 140], radius=16, fill=gold if idx == 0 else th["pill"])
                d.text((188 + x_off, ry + 92), f"0{idx+1}", font=F["h2"], fill="#0D0D0D" if (idx == 0 or tpl_name == "UNMACHINE_GOLD") else "#FFFFFF", anchor="mm")
                d.text((265 + x_off, ry + 68), str(it.get("title", ""))[:26], font=F["h3"], fill="#FFFFFF", anchor="lm")
                d.text((265 + x_off, ry + 125), str(it.get("desc", ""))[:32], font=F["body"], fill=th["sub"], anchor="lm")

    elif stype == "RADIAL_GAUGE":
        cx, cy, rad = 540, 820, 290
        pct = float(sc_cfg.get("percent", 88))
        prog = ease_out_cubic(lt / 2.0)
        d.arc([cx - rad, cy - rad, cx + rad, cy + rad], 180, 360, fill=th["grid"], width=34)
        sweep = int(180 * (pct / 100.0) * prog)
        d.arc([cx - rad, cy - rad, cx + rad, cy + rad], 180, 180 + sweep, fill=gold, width=34)
        ang = math.radians(180 + sweep)
        nx, ny = int(cx + (rad - 55) * math.cos(ang)), int(cy + (rad - 55) * math.sin(ang))
        d.line([(cx, cy), (nx, ny)], fill="#FFFFFF", width=8)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=gold, outline="#FFFFFF", width=4)
        d.text((cx, cy - 110), sc_cfg.get("center_val", f"{int(pct * prog)}%")[:10], font=F["huge"], fill="#FFFFFF", anchor="mm")
        d.rounded_rectangle([130, 960, 950, 1130], radius=22, fill=th["card"], outline=gold, width=4)
        d.text((540, 1045), sc_cfg.get("bottom_text", "KEY SHIFT IN 2026")[:34], font=F["h3"], fill="#FDE047", anchor="mm")

    elif stype == "AREA_CHART":
        ox, oy, gw, gh = 140, 1010, 800, 480
        for gy in range(oy - gh, oy, 120):
            d.line([(ox, gy), (ox + gw, gy)], fill=th["grid"], width=2)
        prog = ease_out_cubic(lt / 2.2)
        steps = max(2, int(45 * prog))
        pts = [(int(ox + (s / 44.0) * gw), int(oy - ((s / 44.0) ** 1.5) * (gh - 60))) for s in range(steps)]
        if len(pts) >= 2:
            poly = [(ox, oy)] + pts + [(pts[-1][0], oy)]
            d.polygon(poly, fill=th["card"])
            d.line(pts, fill=gold, width=10)
            ex, ey = pts[-1]
            d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill="#FFFFFF", outline=gold, width=4)
        d.line([(ox, oy), (ox + gw, oy)], fill="#94A3B8", width=4)
        d.rounded_rectangle([150, 1090, 930, 1190], radius=18, fill=th["card"], outline=gold, width=3)
        d.text((540, 1140), sc_cfg.get("bottom_text", "EXPONENTIAL SHIFT")[:34], font=F["h3"], fill="#FACC15", anchor="mm")

    elif stype == "MULTI_LINE":
        ox, oy, gw, gh = 140, 1000, 800, 480
        for gy in range(oy - gh, oy, 120):
            d.line([(ox, gy), (ox + gw, gy)], fill=th["grid"], width=2)
        d.line([(ox, oy - gh), (ox, oy), (ox + gw, oy)], fill="#94A3B8", width=4)
        prog = ease_out_cubic(lt / 2.2)
        steps = max(2, int(40 * prog))
        pts1 = [(int(ox + (s / 39.0) * gw), int(oy - (0.2 + 0.35 * (s / 39.0)) * gh)) for s in range(steps)]
        pts2 = [(int(ox + (s / 39.0) * gw), int(oy - (0.1 + 0.82 * ((s / 39.0) ** 1.4)) * gh)) for s in range(steps)]
        if len(pts1) >= 2:
            d.line(pts1, fill=(148, 163, 184), width=8)
            d.line(pts2, fill=gold, width=11)
        d.rounded_rectangle([160, 1065, 510, 1130], radius=14, fill=th["card"], outline=(148, 163, 184), width=2)
        d.text((335, 1098), sc_cfg.get("l1", "OLD WAY")[:16], font=F["tag"], fill="#CBD5E1", anchor="mm")
        d.rounded_rectangle([570, 1065, 920, 1130], radius=14, fill=gold)
        d.text((745, 1098), sc_cfg.get("l2", "NEW SHIFT")[:16], font=F["tag"], fill="#0D0D0D", anchor="mm")

    elif stype == "SCATTER_PLOT":
        ox, oy, gw, gh = 150, 1010, 780, 500
        d.line([(ox, oy - gh // 2), (ox + gw, oy - gh // 2)], fill=th["grid"], width=3)
        d.line([(ox + gw // 2, oy - gh), (ox + gw // 2, oy)], fill=th["grid"], width=3)
        d.rectangle([ox, oy - gh, ox + gw, oy], outline="#94A3B8", width=3)
        dots = sc_cfg.get("dots", [("A", 0.25, 0.3), ("B", 0.45, 0.55), ("C", 0.82, 0.85)])[:4]
        for i, (lbl, rx, ry) in enumerate(dots):
            p = ease_out_cubic((lt - i * 0.35) / 0.6)
            if p > 0:
                px, py = int(ox + rx * gw), int(oy - ry * gh)
                r = int((22 + i * 6) * p)
                col = gold if i == len(dots) - 1 else th["accent"]
                d.ellipse([px - r, py - r, px + r, py + r], fill=col, outline="#FFFFFF", width=3)
                d.text((px, py - r - 24), str(lbl)[:14], font=F["small"], fill="#FFFFFF", anchor="mm")

    elif stype == "FUNNEL_CHART":
        stages = sc_cfg.get("stages", [("AWARENESS", "100%"), ("ADOPTION", "65%"), ("DAILY USE", "40%")])[:3]
        widths = [760, 560, 380]
        for i, (lbl, val) in enumerate(stages):
            p = ease_out_cubic((lt - i * 0.4) / 0.6)
            if p > 0:
                w_cur = int(widths[i] * p)
                y0 = 490 + i * 210
                col = gold if i == 2 else (th["accent"] if i == 1 else th["pill"])
                d.rounded_rectangle([540 - w_cur // 2, y0, 540 + w_cur // 2, y0 + 150], radius=22, fill=col, outline="#FFFFFF", width=3)
                tc = "#0D0D0D" if (i == 2 or (i == 0 and tpl_name == "UNMACHINE_GOLD")) else "#FFFFFF"
                d.text((540, y0 + 52), str(lbl)[:22], font=F["h3"], fill=tc, anchor="mm")
                d.text((540, y0 + 106), str(val)[:18], font=F["body"], fill=tc, anchor="mm")

    elif stype == "PIE_SPLIT":
        cx, cy, rad = 540, 710, 230
        pct = float(sc_cfg.get("percent", 72))
        prog = ease_out_cubic(lt / 1.8)
        ang = int(360 * (pct / 100.0) * prog)
        d.pieslice([cx - rad, cy - rad, cx + rad, cy + rad], 0, 360, fill=th["card"], outline="#FFFFFF", width=4)
        if ang > 0:
            d.pieslice([cx - rad, cy - rad, cx + rad, cy + rad], -90, -90 + ang, fill=gold, outline="#FFFFFF", width=4)
        d.text((cx, cy + 290), sc_cfg.get("label", f"{int(pct)}% MAJORITY")[:28], font=F["h2"], fill="#FACC15", anchor="mm")
        d.rounded_rectangle([140, 1075, 940, 1185], radius=18, fill=th["card"], outline=th["grid"], width=3)
        d.text((540, 1130), sc_cfg.get("bottom_text", "KEY RATIO IN 2026")[:34], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "STACKED_BAR":
        segs = sc_cfg.get("segs", [("CORE", 0.55), ("GROWTH", 0.30), ("OTHER", 0.15)])[:3]
        cols = [gold, th["accent"], (148, 163, 184)]
        prog = ease_out_cubic(lt / 1.5)
        x_cur = 120
        total_w = 840
        for i, (lbl, ratio) in enumerate(segs):
            sw = int(total_w * float(ratio) * prog)
            if sw > 10:
                d.rounded_rectangle([x_cur, 610, x_cur + sw - 6, 760], radius=14, fill=cols[i])
            ry = 850 + i * 115
            d.rounded_rectangle([140, ry, 940, ry + 85], radius=16, fill=th["card"], outline=cols[i], width=3)
            d.text((180, ry + 42), str(lbl)[:22], font=F["h3"], fill="#FFFFFF", anchor="lm")
            d.text((900, ry + 42), f"{int(float(ratio) * 100)}%", font=F["h3"], fill=gold if i == 0 else "#CBD5E1", anchor="rm")

    elif stype == "STAT_TRIO":
        stats = sc_cfg.get("stats", [("01", "FAST"), ("02", "FREE"), ("03", "2026")])[:3]
        for i, (big, sub) in enumerate(stats):
            p = ease_out_cubic((lt - i * 0.3) / 0.5)
            if p > 0:
                x0 = 90 + i * 310
                d.rounded_rectangle([x0, 560, x0 + 280, 960], radius=24, fill=th["card"], outline=gold if i == 1 else th["accent"], width=4)
                d.text((x0 + 140, 710), str(big)[:8], font=F["title"], fill=gold if i == 1 else "#FFFFFF", anchor="mm")
                d.text((x0 + 140, 845), str(sub)[:14], font=F["h3"], fill="#CBD5E1", anchor="mm")

    elif stype == "PROS_CONS":
        pros = sc_cfg.get("pros", ["FASTER", "FREE", "GLOBAL"])[:3]
        cons = sc_cfg.get("cons", ["COMPLEX", "NEW", "CHANGING"])[:3]
        d.rounded_rectangle([90, 460, 515, 1110], radius=24, fill=(14, 42, 32), outline=(16, 185, 129), width=4)
        d.text((302, 535), "PROS", font=F["h2"], fill="#34D399", anchor="mm")
        d.rounded_rectangle([565, 460, 990, 1110], radius=24, fill=(44, 20, 24), outline=(239, 68, 68), width=4)
        d.text((777, 535), "CHALLENGES", font=F["h2"], fill="#FCA5A5", anchor="mm")
        for i in range(3):
            p = ease_out_cubic((lt - i * 0.35) / 0.5)
            if p > 0:
                d.text((302, 665 + i * 125), f"+ {pros[i][:16]}", font=F["body"], fill="#FFFFFF", anchor="mm")
                d.text((777, 665 + i * 125), f"- {cons[i][:16]}", font=F["body"], fill="#E2E8F0", anchor="mm")

    elif stype == "QUOTE_CARD":
        p = ease_out_cubic(lt / 0.8)
        d.rounded_rectangle([100, 490, 980, 1080], radius=28, fill=th["card"], outline=gold, width=5)
        d.text((165, 575), "\"", font=F["huge"], fill=gold, anchor="mm")
        q1 = sc_cfg.get("line1", sc_cfg["heading"])[:30]
        q2 = sc_cfg.get("line2", "KEY INSIGHT IN 2026")[:32]
        if p > 0.2:
            d.text((540, 730), q1, font=F["h2"], fill="#FFFFFF", anchor="mm")
            d.text((540, 825), q2, font=F["h3"], fill=th["sub"], anchor="mm")
        d.rounded_rectangle([320, 960, 760, 1030], radius=16, fill=gold)
        d.text((540, 995), sc_cfg.get("source", "VERIFIED REPORT")[:22], font=F["tag"], fill="#0D0D0D", anchor="mm")

    elif stype == "CHECKLIST_ANIM":
        items = sc_cfg.get("items", ["VERIFIED", "FAST", "FREE", "2026 READY"])[:4]
        for i, txt in enumerate(items):
            p = ease_out_cubic((lt - i * 0.4) / 0.5)
            ry = 470 + i * 165
            d.rounded_rectangle([120, ry, 960, ry + 125], radius=20, fill=th["card"], outline=gold if p > 0.5 else th["grid"], width=3)
            d.ellipse([160, ry + 32, 220, ry + 92], fill=gold if p > 0.5 else th["grid"])
            if p > 0.5:
                d.text((190, ry + 62), "OK", font=F["small"], fill="#0D0D0D", anchor="mm")
            d.text((260, ry + 62), str(txt)[:28], font=F["h3"], fill="#FFFFFF", anchor="lm")

    elif stype == "RANKING_LEADERBOARD":
        ranks = sc_cfg.get("ranks", [("TOP PICK", 0.92), ("RUNNER UP", 0.70), ("BASELINE", 0.45)])[:3]
        medals = [gold, (203, 213, 225), (217, 119, 6)]
        for i, (lbl, ratio) in enumerate(ranks):
            p = ease_out_cubic((lt - i * 0.4) / 0.7)
            ry = 490 + i * 215
            d.rounded_rectangle([110, ry, 970, ry + 165], radius=22, fill=th["card"], outline=medals[i], width=4)
            d.ellipse([145, ry + 38, 235, ry + 128], fill=medals[i])
            d.text((190, ry + 83), f"#{i+1}", font=F["h2"], fill="#0D0D0D", anchor="mm")
            d.text((270, ry + 55), str(lbl)[:24], font=F["h3"], fill="#FFFFFF", anchor="lm")
            bw = max(30, int(620 * float(ratio) * p))
            d.rounded_rectangle([270, ry + 100, 270 + bw, ry + 132], radius=10, fill=medals[i])

    elif stype == "MILESTONE_ROADMAP":
        nodes = sc_cfg.get("nodes", ["BEFORE", "TODAY", "NEXT"])[:3]
        d.line([(200, 740), (880, 740)], fill=th["grid"], width=10)
        prog = ease_out_cubic(lt / 2.0)
        d.line([(200, 740), (int(200 + 680 * prog), 740)], fill=gold, width=10)
        for i, lbl in enumerate(nodes):
            nx = 200 + i * 340
            active_n = prog >= (i * 0.45)
            d.ellipse([nx - 42, 740 - 42, nx + 42, 740 + 42], fill=gold if active_n else th["card"], outline="#FFFFFF", width=5)
            d.text((nx, 740), f"0{i+1}", font=F["h3"], fill="#0D0D0D" if active_n else "#FFFFFF", anchor="mm")
            d.text((nx, 855), str(lbl)[:14], font=F["h3"], fill="#FFFFFF", anchor="mm")
        d.rounded_rectangle([150, 1000, 930, 1130], radius=20, fill=th["card"], outline=gold, width=3)
        d.text((540, 1065), sc_cfg.get("bottom_text", "2026 TIMELINE")[:34], font=F["h3"], fill="#FACC15", anchor="mm")

    elif stype == "COUNTER_FLIP":
        cx, cy = 540, 710
        prog = ease_out_cubic(lt / 1.8)
        target = int(sc_cfg.get("target", 100))
        suffix = sc_cfg.get("suffix", "%")
        d.rounded_rectangle([160, 500, 920, 920], radius=34, fill=th["card"], outline=gold, width=6)
        d.text((cx, cy - 35), f"{int(target * prog)}{suffix}", font=F["huge"], fill="#FACC15", anchor="mm")
        d.text((cx, cy + 95), sc_cfg.get("sub_label", "VERIFIED METRIC")[:24], font=F["h2"], fill="#FFFFFF", anchor="mm")
        d.rounded_rectangle([150, 1005, 930, 1125], radius=18, fill=th["card"], outline=th["accent"], width=3)
        d.text((540, 1065), sc_cfg.get("bottom_text", "KEY 2026 MILESTONE")[:34], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "RADAR_WEB":
        cx, cy, rad = 540, 740, 260
        for ring in (0.4, 0.7, 1.0):
            pts = [(cx + int(rad * ring * math.cos(math.radians(72 * k - 90))), cy + int(rad * ring * math.sin(math.radians(72 * k - 90)))) for k in range(5)]
            d.polygon(pts, outline=th["grid"], width=2)
        vals = sc_cfg.get("vals", [0.85, 0.75, 0.92, 0.68, 0.88])[:5]
        prog = ease_out_cubic(lt / 1.6)
        vpts = [(cx + int(rad * float(vals[k]) * prog * math.cos(math.radians(72 * k - 90))), cy + int(rad * float(vals[k]) * prog * math.sin(math.radians(72 * k - 90)))) for k in range(5)]
        d.polygon(vpts, fill=th["card"], outline=gold, width=5)
        lbls = sc_cfg.get("labels", ["SPEED", "SCALE", "COST", "TECH", "IMPACT"])[:5]
        for k, lb in enumerate(lbls):
            lx = cx + int((rad + 55) * math.cos(math.radians(72 * k - 90)))
            ly = cy + int((rad + 45) * math.sin(math.radians(72 * k - 90)))
            d.text((lx, ly), str(lb)[:10], font=F["small"], fill="#FFFFFF", anchor="mm")

    elif stype == "BUBBLE_COMPARE":
        bubbles = sc_cfg.get("bubbles", [("OLD", 95, 250), ("NOW", 145, 540), ("NEXT", 190, 810)])[:3]
        for i, (lbl, r_max, cx) in enumerate(bubbles):
            p = ease_out_cubic((lt - i * 0.3) / 0.7)
            r = max(12, int(r_max * p))
            cy = 740
            col = gold if i == 2 else (th["accent"] if i == 1 else th["card"])
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline="#FFFFFF", width=4)
            d.text((cx, cy), str(lbl)[:10], font=F["h3"], fill="#0D0D0D" if i == 2 else "#FFFFFF", anchor="mm")

    elif stype == "WATERFALL_CHART":
        bars = sc_cfg.get("bars", [("BASE", 0.35, 0.0), ("GAIN", 0.45, 0.35), ("TOTAL", 0.80, 0.0)])[:3]
        base_y, max_h = 1040, 500
        d.line([(120, base_y), (960, base_y)], fill="#94A3B8", width=4)
        for i, (lbl, h_r, off_r) in enumerate(bars):
            p = ease_out_cubic((lt - i * 0.35) / 0.7)
            cx = 240 + i * 300
            y_bot = base_y - int(max_h * float(off_r))
            y_top = y_bot - max(20, int(max_h * float(h_r) * p))
            col = gold if i == 2 else ((16, 185, 129) if i == 1 else (148, 163, 184))
            d.rounded_rectangle([cx - 85, y_top, cx + 85, y_bot], radius=14, fill=col)
            d.text((cx, base_y + 42), str(lbl)[:12], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "CANDLE_TREND":
        ox, oy, gw, gh = 140, 1020, 800, 480
        d.line([(ox, oy), (ox + gw, oy)], fill="#94A3B8", width=4)
        candles = [(0.15, 0.35), (0.30, 0.50), (0.42, 0.40), (0.38, 0.72), (0.65, 0.92)]
        for i, (lo, hi) in enumerate(candles):
            p = ease_out_cubic((lt - i * 0.25) / 0.5)
            cx = ox + 90 + i * 155
            y1 = oy - int(max(lo, hi) * gh * p)
            y2 = oy - int(min(lo, hi) * gh * p)
            col = gold if hi >= lo else (239, 68, 68)
            d.line([(cx, y1 - 35), (cx, y2 + 35)], fill=col, width=5)
            d.rounded_rectangle([cx - 34, y1, cx + 34, max(y1 + 20, y2)], radius=8, fill=col)
        d.rounded_rectangle([160, 1090, 920, 1185], radius=18, fill=th["card"], outline=gold, width=3)
        d.text((540, 1138), sc_cfg.get("bottom_text", "UPWARD MOMENTUM")[:34], font=F["h3"], fill="#FACC15", anchor="mm")

    elif stype == "STEP_LINE_CHART":
        ox, oy, gw, gh = 140, 1010, 800, 480
        d.line([(ox, oy - gh), (ox, oy), (ox + gw, oy)], fill="#94A3B8", width=4)
        pts = [(ox, oy - 70), (ox + 260, oy - 70), (ox + 260, oy - 220), (ox + 530, oy - 220), (ox + 530, oy - 410), (ox + 780, oy - 410)]
        prog = ease_out_cubic(lt / 2.0)
        n_pts = max(2, int(len(pts) * prog))
        d.line(pts[:n_pts], fill=gold, width=10)
        for px, py in pts[:n_pts]:
            d.ellipse([px - 10, py - 10, px + 10, py + 10], fill="#FFFFFF", outline=gold, width=3)

    elif stype == "LOLLIPOP_CHART":
        items = sc_cfg.get("items", [("FACTOR A", 0.90), ("FACTOR B", 0.68), ("FACTOR C", 0.48)])[:3]
        for i, (lbl, ratio) in enumerate(items):
            p = ease_out_cubic((lt - i * 0.35) / 0.7)
            y = 540 + i * 210
            d.text((140, y - 48), str(lbl)[:26], font=F["h3"], fill="#FFFFFF", anchor="lm")
            ex = 140 + max(30, int(740 * float(ratio) * p))
            d.line([(140, y + 18), (ex, y + 18)], fill=gold if i == 0 else th["accent"], width=12)
            d.ellipse([ex - 28, y - 10, ex + 28, y + 46], fill=gold if i == 0 else th["accent"], outline="#FFFFFF", width=4)

    elif stype == "RING_GAUGES_3":
        rings = sc_cfg.get("rings", [("SPEED", 92), ("COST", 100), ("IMPACT", 86)])[:3]
        prog = ease_out_cubic(lt / 1.8)
        for i, (lbl, pct) in enumerate(rings):
            cx, cy, r = 210 + i * 330, 740, 115
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=th["grid"], width=18)
            d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + int(360 * (float(pct) / 100.0) * prog), fill=gold if i == 1 else th["accent"], width=18)
            d.text((cx, cy), f"{int(pct * prog)}%", font=F["h2"], fill="#FFFFFF", anchor="mm")
            d.text((cx, cy + 165), str(lbl)[:12], font=F["h3"], fill=gold, anchor="mm")

    elif stype == "ALERT_BREAKING":
        pulse = 4 + int(4 * abs(math.sin(t_global * 5.0)))
        d.rounded_rectangle([100, 490, 980, 1080], radius=28, fill=th["card"], outline=(239, 68, 68), width=pulse)
        d.rounded_rectangle([320, 455, 760, 525], radius=18, fill=(239, 68, 68))
        d.text((540, 490), "BREAKING UPDATE", font=F["h3"], fill="#FFFFFF", anchor="mm")
        d.text((540, 720), sc_cfg.get("line1", sc_cfg["heading"])[:28], font=F["h2"], fill="#FFFFFF", anchor="mm")
        d.text((540, 845), sc_cfg.get("line2", "MAJOR DEVELOPMENT")[:32], font=F["h3"], fill=gold, anchor="mm")

    elif stype == "NUMBER_SPOTLIGHT":
        p = ease_out_cubic(lt / 0.8)
        d.text((540, 620), sc_cfg.get("big", "2026")[:8], font=F["huge"], fill=gold, anchor="mm")
        uw = int(520 * p)
        d.line([(540 - uw // 2, 715), (540 + uw // 2, 715)], fill="#FFFFFF", width=6)
        d.rounded_rectangle([120, 800, 960, 1080], radius=24, fill=th["card"], outline=th["grid"], width=3)
        d.text((540, 900), sc_cfg.get("line1", sc_cfg["heading"])[:30], font=F["h2"], fill="#FFFFFF", anchor="mm")
        d.text((540, 985), sc_cfg.get("line2", "KEY HIGHLIGHT")[:34], font=F["body"], fill=th["sub"], anchor="mm")

    elif stype == "VERSUS_BADGE":
        d.rounded_rectangle([90, 490, 490, 1020], radius=24, fill=th["card"], outline="#94A3B8", width=4)
        d.text((290, 620), sc_cfg.get("left_title", "BEFORE")[:14], font=F["h2"], fill="#CBD5E1", anchor="mm")
        d.text((290, 770), sc_cfg.get("left_sub", "OLD SYSTEM")[:18], font=F["h3"], fill="#94A3B8", anchor="mm")
        d.rounded_rectangle([590, 490, 990, 1020], radius=24, fill=th["card"], outline=gold, width=5)
        d.text((790, 620), sc_cfg.get("right_title", "NOW")[:14], font=F["h2"], fill=gold, anchor="mm")
        d.text((790, 770), sc_cfg.get("right_sub", "NEW SHIFT")[:18], font=F["h3"], fill="#FFFFFF", anchor="mm")
        d.ellipse([485, 695, 595, 805], fill=gold, outline="#FFFFFF", width=4)
        d.text((540, 750), "VS", font=F["h2"], fill="#0D0D0D", anchor="mm")

    elif stype == "KEY_WORD_HIGHLIGHT":
        p = ease_out_cubic(lt / 1.0)
        d.rounded_rectangle([110, 520, 970, 1040], radius=26, fill=th["card"], outline=th["grid"], width=3)
        hw = max(40, int(800 * p))
        d.rounded_rectangle([140, 675, 140 + hw, 775], radius=14, fill=gold)
        d.text((540, 610), sc_cfg.get("top_line", "KEY POINT")[:28], font=F["h3"], fill="#CBD5E1", anchor="mm")
        hl_raw = sc_cfg.get("highlight", sc_cfg["heading"])
        hl_font = F["h2"] if d.textlength(hl_raw, font=F["h2"]) <= 740 else F["h3"]
        hl_fit = fit_text_lines(d, hl_raw, 740, hl_font, max_lines=1)[0]
        d.text((540, 725), hl_fit, font=hl_font, fill="#0D0D0D", anchor="mm")
        d.text((540, 885), sc_cfg.get("sub", "VERIFIED UPDATE")[:32], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "THREE_PILLARS":
        pillars = sc_cfg.get("pillars", [("01", "WHAT"), ("02", "WHY"), ("03", "NEXT")])[:3]
        for i, (num, lbl) in enumerate(pillars):
            p = ease_out_cubic((lt - i * 0.3) / 0.6)
            x0 = 95 + i * 310
            y_top = int(1050 - 540 * p)
            d.rounded_rectangle([x0, y_top, x0 + 270, 1070], radius=22, fill=th["card"], outline=gold if i == 1 else th["accent"], width=4)
            d.text((x0 + 135, y_top + 95), str(num)[:4], font=F["title"], fill=gold, anchor="mm")
            d.text((x0 + 135, y_top + 230), str(lbl)[:14], font=F["h3"], fill="#FFFFFF", anchor="mm")

    elif stype == "FLOW_ARROWS":
        steps = sc_cfg.get("steps", ["STEP 1", "STEP 2", "RESULT"])[:3]
        for i, st in enumerate(steps):
            p = ease_out_cubic((lt - i * 0.35) / 0.5)
            ry = 480 + i * 225
            if p > 0:
                d.rounded_rectangle([180, ry, 900, ry + 140], radius=20, fill=gold if i == 2 else th["card"], outline="#FFFFFF", width=3)
                d.text((540, ry + 70), str(st)[:26], font=F["h2"], fill="#0D0D0D" if i == 2 else "#FFFFFF", anchor="mm")
                if i < 2:
                    d.line([(540, ry + 145), (540, ry + 215)], fill=gold, width=6)

    elif stype == "FAQ_QA":
        p1 = ease_out_cubic(lt / 0.6)
        p2 = ease_out_cubic((lt - 0.6) / 0.7)
        if p1 > 0:
            d.rounded_rectangle([110, 480, 970, 720], radius=24, fill=th["card"], outline=th["accent"], width=4)
            d.text((160, 545), "Q:", font=F["h2"], fill=gold, anchor="lm")
            d.text((230, 545), sc_cfg.get("q", "WHY DOES THIS MATTER?")[:28], font=F["h3"], fill="#FFFFFF", anchor="lm")
        if p2 > 0:
            d.rounded_rectangle([110, 780, 970, 1070], radius=24, fill=th["card"], outline=gold, width=4)
            d.text((160, 845), "A:", font=F["h2"], fill=(52, 211, 153), anchor="lm")
            d.text((230, 845), sc_cfg.get("a", "DIRECT GLOBAL IMPACT")[:28], font=F["h3"], fill="#FFFFFF", anchor="lm")

    elif stype == "CTA_SUMMARY":
        d.rounded_rectangle([110, 490, 970, 1060], radius=28, fill=th["card"], outline=gold, width=5)
        l1 = fit_text_lines(d, sc_cfg.get("line1", "WHAT DO YOU THINK?"), 780, F["h2"], max_lines=2)
        for li, ln in enumerate(l1):
            d.text((540, 600 + li * 52), ln, font=F["h2"], fill="#FFFFFF", anchor="mm")
        l2 = fit_text_lines(d, sc_cfg.get("line2", "KEY TAKEAWAY"), 780, F["h3"], max_lines=2)
        for li, ln in enumerate(l2):
            d.text((540, 730 + li * 44), ln, font=F["h3"], fill=gold, anchor="mm")
        d.rounded_rectangle([200, 865, 880, 965], radius=24, fill=gold)
        btn_txt = sc_cfg.get("cta_btn", "SHARE YOUR VIEW BELOW")
        b_font = F["body"] if d.textlength(btn_txt, font=F["body"]) <= 620 else F["small"]
        b_fit = fit_text_lines(d, btn_txt, 620, b_font, max_lines=1)[0]
        d.text((540, 915), b_fit, font=b_font, fill="#0D0D0D", anchor="mm")

    elif stype == "CHECKER_SHADOW_ILLUSION":
        p = ease_out_cubic(lt / 1.2)
        d.rounded_rectangle([100, 440, 980, 1120], radius=24, fill=(18, 22, 34), outline=th["accent"], width=4)
        bx0, by0, cell = 240, 500, 112
        same_shade = (120, 120, 120)
        for rr in range(5):
            for cc in range(5):
                cx0, cy0 = bx0 + cc * cell, by0 + rr * cell
                in_shadow = (rr >= 2 and cc >= 2)
                is_light = ((rr + cc) % 2 == 1)
                if (rr == 1 and cc == 1) or (rr == 3 and cc == 3):
                    fill_col = same_shade
                elif in_shadow:
                    fill_col = (120, 120, 120) if is_light else (58, 58, 64)
                else:
                    fill_col = (224, 224, 228) if is_light else (120, 120, 120)
                d.rectangle([cx0, cy0, cx0 + cell, cy0 + cell], fill=fill_col, outline=(30, 34, 46), width=1)
        # Cylinder casting shadow at top-right
        d.ellipse([660, 460, 810, 650], fill=(38, 120, 96), outline=(140, 230, 190), width=3)
        d.text((bx0 + 1 * cell + cell // 2, by0 + 1 * cell + cell // 2), "A", font=F["h2"], fill="#FFFFFF", anchor="mm")
        d.text((bx0 + 3 * cell + cell // 2, by0 + 3 * cell + cell // 2), "B", font=F["h2"], fill="#FFFFFF", anchor="mm")
        if p > 0.55 or sc_cfg.get("show_proof_strip", False):
            # Identical-luminance connecting strip proving A == B physically
            d.polygon([
                (bx0 + cell + 42, by0 + cell + 90),
                (bx0 + cell + 78, by0 + cell + 90),
                (bx0 + 3 * cell + 78, by0 + 3 * cell + 22),
                (bx0 + 3 * cell + 42, by0 + 3 * cell + 22),
            ], fill=same_shade)
            d.text((540, 1085), "A = B (समान भौतिक चमक: RGB 120,120,120)", font=F["small"], fill="#FDE047", anchor="mm")

    elif stype == "UI_APP_WINDOW":
        # Minimalist macOS browser window + floating callout pills (@TGH-tech18 + @deepoffduty inspired)
        p = ease_out_cubic(lt / 0.8)
        d.rounded_rectangle([95, 450, 985, 1020], radius=24, fill=(244, 245, 249), outline=th["accent"], width=4)
        d.rounded_rectangle([95, 450, 985, 515], radius=24, fill=(228, 231, 239))
        d.rectangle([95, 490, 985, 515], fill=(228, 231, 239))
        for di, dc in enumerate([(239, 68, 68), (245, 158, 11), (16, 185, 129)]):
            d.ellipse([125 + di * 30, 472, 145 + di * 30, 492], fill=dc)
        d.rounded_rectangle([240, 466, 940, 500], radius=12, fill=(255, 255, 255))
        d.text((590, 483), fit_text_word(d, sc_cfg.get("url", "aistudio.google.com"), 640, F["small"]), font=F["small"], fill="#475569", anchor="mm")
        d.text((540, 600), fit_text_word(d, sc_cfg.get("app_title", "FREE AI WORKSPACE"), 720, F["h2"]), font=F["h2"], fill="#0F172A", anchor="mm")
        d.rounded_rectangle([145, 655, 935, 800], radius=16, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        d.text((180, 728), fit_text_word(d, sc_cfg.get("prompt_txt", "Prompt: Build & test AI in browser"), 710, F["body"]), font=F["body"], fill="#334155", anchor="lm")
        d.rounded_rectangle([145, 830, 935, 960], radius=16, fill=(238, 242, 255), outline=th["accent"], width=2)
        d.text((180, 895), fit_text_word(d, sc_cfg.get("out_txt", "Output: Instant free local run"), 710, F["body"]), font=F["body"], fill="#312E81", anchor="lm")
        pills = sc_cfg.get("pills", ["RUNS IN BROWSER", "RS 0 FREE TIER", "NO CARD"])[:3]
        for pi, pl in enumerate(pills):
            if p > 0.3 + pi * 0.2:
                px = 120 + pi * 290
                d.rounded_rectangle([px, 1055, px + 265, 1118], radius=22, fill=(20, 16, 44), outline=th["accent"], width=3)
                d.text((px + 132, 1086), fit_text_word(d, str(pl), 235, F["small"]), font=F["small"], fill="#FFFFFF", anchor="mm")

    elif stype == "UI_SPLIT_CARDS":
        # Side-by-side light/dark SaaS feature mockup cards (@deepoffduty inspired)
        p = ease_out_cubic(lt / 0.8)
        d.rounded_rectangle([90, 470, 520, 1060], radius=24, fill=(248, 250, 252), outline=th["accent"], width=4)
        d.text((305, 535), sc_cfg.get("left_head", "FEATURES")[:16], font=F["h3"], fill="#0F172A", anchor="mm")
        for ri, row in enumerate(sc_cfg.get("left_rows", ["1M+ TOKENS", "CODE & PDF", "FAST API", "FREE TIER"])[:4]):
            ry = 605 + ri * 100
            d.rounded_rectangle([125, ry, 485, ry + 72], radius=14, fill=(237, 233, 254) if ri == 0 else (241, 245, 249))
            r_txt = str(row)
            r_font = F["body"] if d.textlength(r_txt, font=F["body"]) <= 325 else F["small"]
            r_fit = fit_text_lines(d, r_txt, 325, r_font, max_lines=1)[0]
            d.text((305, ry + 36), r_fit, font=r_font, fill="#4C1D95" if ri == 0 else "#334155", anchor="mm")
        d.rounded_rectangle([560, 470, 990, 1060], radius=24, fill=(18, 14, 40), outline=th["accent"], width=4)
        d.text((775, 535), sc_cfg.get("right_head", "ACCESS")[:16], font=F["h3"], fill="#FFFFFF", anchor="mm")
        for ri, row in enumerate(sc_cfg.get("right_rows", ["GMAIL LOGIN", "RS 0 COST", "NO WAITLIST", "2026 READY"])[:4]):
            ry = 605 + ri * 100
            if p > 0.2 + ri * 0.15:
                d.rounded_rectangle([595, ry, 955, ry + 72], radius=14, fill=(30, 24, 66), outline=th["accent"], width=2)
                r_txt = f"{str(row)}  OK"
                r_font = F["body"] if d.textlength(r_txt, font=F["body"]) <= 325 else F["small"]
                r_fit = fit_text_lines(d, r_txt, 325, r_font, max_lines=1)[0]
                d.text((775, ry + 36), r_fit, font=r_font, fill="#C4B5FD", anchor="mm")

    # Semantic phrase-level English caption segments (3-7 words, high contrast, safe-zone aligned)
    if spec.get("kinetic_captions") and spec.get("_timings"):
        active_seg = None
        for pt in spec["_timings"]:
            for seg in pt.get("segments", []):
                if seg["start"] <= t_global <= seg["end"] + 0.15:
                    active_seg = seg["text"]
                    break
            if active_seg:
                break
        if active_seg:
            lines = fit_text_lines(d, active_seg, 840, F["h2"], max_lines=2)
            box_h = 56 * len(lines) + 34
            d.rounded_rectangle([95, 1275, 985, 1275 + box_h], radius=18, fill=(10, 12, 22), outline=th["accent"], width=2)
            for li, ln in enumerate(lines):
                d.text((540, 1308 + li * 54), ln, font=F["h2"], fill="#FFFFFF", anchor="mm")

    # Bottom-left watermark + Optional animated EngineCore mascot
    d.text((85, 1690), "@thefact-engine", font=F["small"], fill="#9CA3AF", anchor="lm")
    if spec.get("show_mascot", False):
        mx = 920 + int(4 * math.cos(t_global * 2.2))
        my = 1650 + int(6 * math.sin(t_global * 3.0))
        aura_r = 70 + int(5 * abs(math.sin(t_global * 2.8)))
        d.ellipse([mx - aura_r, my - aura_r, mx + aura_r, my + aura_r], fill=(45, 38, 12))
        d.rounded_rectangle([mx - 52, my - 48, mx + 52, my + 48], radius=20, fill=(18, 18, 18), outline=(255, 255, 255), width=5)
        d.rounded_rectangle([mx - 42, my - 38, mx + 42, my + 38], radius=14, fill=(24, 24, 24), outline=gold, width=3)
        d.line([(mx, my - 48), (mx, my - 66)], fill=(255, 255, 255), width=4)
        ant_r = 8 + (2 if (int(t_global * 4) % 2 == 0) else 0)
        d.ellipse([mx - ant_r, my - 66 - ant_r, mx + ant_r, my - 66 + ant_r], fill=gold, outline=(255, 255, 255), width=2)
        expr = int(t_global * 1.5) % 9
        if expr in (0, 1):
            d.arc([mx - 26, my - 12, mx - 6, my + 4], 180, 360, fill="#FFFFFF", width=4)
            d.arc([mx + 6, my - 12, mx + 26, my + 4], 180, 360, fill="#FFFFFF", width=4)
        elif expr == 5:
            d.ellipse([mx - 26, my - 16, mx - 6, my + 8], fill=gold)
            d.ellipse([mx + 6, my - 16, mx + 26, my + 8], fill=gold)
        else:
            d.ellipse([mx - 24, my - 14, mx - 8, my + 6], fill="#FFFFFF")
            d.ellipse([mx + 8, my - 14, mx + 24, my + 6], fill="#FFFFFF")
        d.arc([mx - 14, my + 8, mx + 14, my + 26], 10, 170, fill=gold, width=4)

    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

async def build_episode(spec_path):
    with open(spec_path, "r", encoding="utf-8") as f:
        spec = json.load(f)

    def _norm_obj(o):
        if isinstance(o, str):
            return normalize_render_text(o)
        if isinstance(o, list):
            return [_norm_obj(x) for x in o]
        if isinstance(o, dict):
            return {k: _norm_obj(v) for k, v in o.items()}
        return o

    spec = _norm_obj(spec)

    sid = spec["id"]
    tpl_name = spec.get("template", "CYBER_GRID")
    th = TEMPLATES.get(tpl_name, TEMPLATES["CYBER_GRID"])

    voice_wav  = f"{OUT_DIR}/{sid}_voice.wav"
    sfx_wav    = f"{OUT_DIR}/{sid}_sfx.wav"
    ass_path   = f"{OUT_DIR}/{sid}_subs.ass"
    silent_mp4 = f"{OUT_DIR}/{sid}_silent.mp4"
    final_mp4  = f"{OUT_DIR}/{sid}.mp4"

    srt_path   = f"{OUT_DIR}/{sid}.srt"
    dur, scene_starts, phrase_timings = await generate_hindi_voice_and_english_subs(
        sid, spec.get("voice", "hi-IN-SwaraNeural"), spec["phrases"], ass_path, voice_wav, srt_path=srt_path
    )
    spec["_timings"] = phrase_timings
    transitions = [scene_starts[k] for k in sorted(scene_starts.keys()) if k > 0]
    build_sfx_track(dur, transitions, sfx_wav)

    total_frames = int(math.ceil(dur * FPS))
    proc = subprocess.Popen([
        FFMPEG, "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        silent_mp4
    ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    anim_mode = spec.get("anim_mode", "SLIDE_LEFT")
    flow_style = spec.get("flow_style", "TOP_BAR")
    prev_scene_idx = -1
    prev_frame_bgr = None
    last_frame_bgr = None

    for f_i in range(total_frames):
        t_cur = f_i / FPS
        raw_bgr = draw_scene_frame(t_cur, scene_starts, spec)
        # Continuous flow animations (5 rotating styles)
        ratio = min(1.0, t_cur / max(0.1, dur))
        prog_w = max(8, int(W * ratio))
        if flow_style == "DUAL_BEAM":
            cv2.rectangle(raw_bgr, (0, 0), (W, 10), (32, 32, 32), -1)
            cv2.rectangle(raw_bgr, (0, 0), (prog_w, 10), (21, 204, 250), -1)
            cv2.rectangle(raw_bgr, (W - prog_w, H - 10), (W, H), (21, 204, 250), -1)
        elif flow_style == "CORNER_RIBBON":
            cv2.rectangle(raw_bgr, (0, 0), (prog_w, 10), (21, 204, 250), -1)
            cv2.circle(raw_bgr, (prog_w, 10), 10, (255, 255, 255), -1)
        elif flow_style == "PULSE_BORDER":
            glow = int(120 + 110 * abs(math.sin(t_cur * 2.5)))
            cv2.rectangle(raw_bgr, (8, 8), (W - 8, H - 8), (20, glow, 220), 4)
            cv2.rectangle(raw_bgr, (0, 0), (prog_w, 10), (21, 204, 250), -1)
        elif flow_style == "DOT_TRACKER":
            cv2.line(raw_bgr, (140, 22), (940, 22), (55, 55, 55), 4)
            cv2.line(raw_bgr, (140, 22), (int(140 + 800 * ratio), 22), (21, 204, 250), 5)
            for ni in range(5):
                nx = 140 + ni * 200
                col = (21, 204, 250) if ratio >= (ni / 4.2) else (80, 80, 80)
                cv2.circle(raw_bgr, (nx, 22), 10, col, -1)
        else:
            cv2.rectangle(raw_bgr, (0, 0), (W, 10), (32, 32, 32), -1)
            cv2.rectangle(raw_bgr, (0, 0), (prog_w, 10), (21, 204, 250), -1)

        active_sc = 0
        for sc in sorted(scene_starts.keys()):
            if t_cur >= scene_starts[sc]:
                active_sc = sc
        if prev_scene_idx != active_sc:
            if prev_scene_idx != -1 and last_frame_bgr is not None:
                prev_frame_bgr = last_frame_bgr.copy()
            prev_scene_idx = active_sc

        frame_bgr = raw_bgr
        dt = t_cur - scene_starts.get(active_sc, 0.0)
        if 0.0 <= dt < 0.42 and prev_frame_bgr is not None:
            p = ease_out_cubic(dt / 0.42)
            base_bg = prev_frame_bgr if prev_frame_bgr is not None else np.full((H, W, 3), th["bg"][::-1], dtype=np.uint8)
            if anim_mode in ("SLIDE_LEFT", "SLIDE_RIGHT"):
                shift = int((1.0 - p) * W) if anim_mode == "SLIDE_LEFT" else -int((1.0 - p) * W)
                out_shift = shift - W if anim_mode == "SLIDE_LEFT" else shift + W
                c_in = cv2.warpAffine(raw_bgr, np.float32([[1, 0, shift], [0, 1, 0]]), (W, H))
                c_out = cv2.warpAffine(base_bg, np.float32([[1, 0, out_shift], [0, 1, 0]]), (W, H))
                if anim_mode == "SLIDE_LEFT":
                    frame_bgr = np.where(np.arange(W)[None, :, None] >= shift, c_in, c_out)
                else:
                    frame_bgr = np.where(np.arange(W)[None, :, None] <= W + shift, c_in, c_out)
            elif anim_mode in ("SLIDE_UP", "SLIDE_DOWN", "DROP_BOUNCE"):
                dy = int((1.0 - p) * 320) if anim_mode == "SLIDE_UP" else -int((1.0 - p) * 320)
                c_in = cv2.warpAffine(raw_bgr, np.float32([[1, 0, 0], [0, 1, dy]]), (W, H), borderValue=th["bg"][::-1])
                frame_bgr = cv2.addWeighted(c_in, p, base_bg, 1.0 - p, 0)
            elif anim_mode == "ZOOM_IN":
                sc_f = 0.86 + 0.14 * p
                nw, nh = int(W * sc_f), int(H * sc_f)
                rz = cv2.resize(raw_bgr, (nw, nh))
                canvas = base_bg.copy()
                x0, y0 = (W - nw) // 2, (H - nh) // 2
                canvas[y0:y0 + nh, x0:x0 + nw] = cv2.addWeighted(rz, p, canvas[y0:y0 + nh, x0:x0 + nw], 1.0 - p, 0)
                frame_bgr = canvas
            elif anim_mode == "ZOOM_OUT":
                sc_f = 1.14 - 0.14 * p
                nw, nh = int(W * sc_f), int(H * sc_f)
                rz = cv2.resize(raw_bgr, (nw, nh))
                x0, y0 = (nw - W) // 2, (nh - H) // 2
                frame_bgr = cv2.addWeighted(rz[y0:y0 + H, x0:x0 + W], p, base_bg, 1.0 - p, 0)
            elif anim_mode == "SPLIT_WIPE":
                half = int((W // 2) * p)
                canvas = base_bg.copy()
                canvas[:, W // 2 - half:W // 2 + half] = raw_bgr[:, W // 2 - half:W // 2 + half]
                cv2.line(canvas, (W // 2 - half, 0), (W // 2 - half, H), (21, 204, 250), 4)
                cv2.line(canvas, (W // 2 + half, 0), (W // 2 + half, H), (21, 204, 250), 4)
                frame_bgr = canvas
            elif anim_mode == "IRIS_CIRCLE":
                mask = np.zeros((H, W), dtype=np.uint8)
                cv2.circle(mask, (W // 2, H // 2), max(10, int(1200 * p)), 255, -1)
                frame_bgr = np.where(mask[:, :, None] == 255, raw_bgr, base_bg)
            elif anim_mode == "PULSE_FLASH":
                blended = cv2.addWeighted(raw_bgr, p, base_bg, 1.0 - p, 0)
                frame_bgr = np.clip(blended.astype(np.float32) + (1.0 - p) * 35.0, 0, 255).astype(np.uint8)
            elif anim_mode == "CROSSFADE":
                frame_bgr = cv2.addWeighted(raw_bgr, p, base_bg, 1.0 - p, 0)
            elif anim_mode == "WIPE_LEFT":
                wx = max(1, min(W - 1, int(W * p)))
                frame_bgr = base_bg.copy()
                frame_bgr[:, :wx] = raw_bgr[:, :wx]
                cv2.line(frame_bgr, (wx, 0), (wx, H), (21, 204, 250), 5)
            elif anim_mode == "WIPE_RIGHT":
                wx = max(1, min(W - 1, int(W * (1.0 - p))))
                frame_bgr = base_bg.copy()
                frame_bgr[:, wx:] = raw_bgr[:, wx:]
                cv2.line(frame_bgr, (wx, 0), (wx, H), (21, 204, 250), 5)
            elif anim_mode == "WIPE_DOWN":
                wy = max(1, min(H - 1, int(H * p)))
                frame_bgr = base_bg.copy()
                frame_bgr[:wy, :] = raw_bgr[:wy, :]
                cv2.line(frame_bgr, (0, wy), (W, wy), (21, 204, 250), 5)
            elif anim_mode == "WIPE_UP":
                wy = max(1, min(H - 1, int(H * (1.0 - p))))
                frame_bgr = base_bg.copy()
                frame_bgr[wy:, :] = raw_bgr[wy:, :]
                cv2.line(frame_bgr, (0, wy), (W, wy), (21, 204, 250), 5)
            elif anim_mode == "DIAGONAL_WIPE":
                yy, xx = np.ogrid[:H, :W]
                thresh = p * (W + H)
                frame_bgr = np.where((xx + yy * 0.6)[:, :, None] <= thresh, raw_bgr, base_bg)
            elif anim_mode == "BLINDS_HORIZ":
                frame_bgr = base_bg.copy()
                bh = H // 8
                sh = max(1, int(bh * p))
                for b_i in range(8):
                    y0 = b_i * bh
                    frame_bgr[y0:min(H, y0 + sh), :] = raw_bgr[y0:min(H, y0 + sh), :]
            elif anim_mode == "BLINDS_VERT":
                frame_bgr = base_bg.copy()
                bw = W // 6
                sw = max(1, int(bw * p))
                for b_i in range(6):
                    x0 = b_i * bw
                    frame_bgr[:, x0:min(W, x0 + sw)] = raw_bgr[:, x0:min(W, x0 + sw)]
            elif anim_mode == "ROTATE_ZOOM":
                ang = (1.0 - p) * -8.0
                sc_f = 0.90 + 0.10 * p
                M = cv2.getRotationMatrix2D((W // 2, H // 2), ang, sc_f)
                rot = cv2.warpAffine(raw_bgr, M, (W, H), borderValue=th["bg"][::-1])
                frame_bgr = cv2.addWeighted(rot, p, base_bg, 1.0 - p, 0)
            elif anim_mode == "CARD_FLIP":
                canvas = np.full((H, W, 3), th["bg"][::-1], dtype=np.uint8)
                if p < 0.5:
                    nw = max(4, int(W * (1.0 - p * 2.0)))
                    rz = cv2.resize(base_bg, (nw, H))
                else:
                    nw = max(4, int(W * ((p - 0.5) * 2.0)))
                    rz = cv2.resize(raw_bgr, (nw, H))
                x0 = (W - nw) // 2
                canvas[:, x0:x0 + nw] = rz
                frame_bgr = canvas

        last_frame_bgr = raw_bgr
        proc.stdin.write(frame_bgr.tobytes())
    proc.stdin.close()
    v_rc = proc.wait()
    if v_rc != 0 or not os.path.exists(silent_mp4):
        raise RuntimeError(f"Silent video encode failed ({v_rc}) for {silent_mp4}")

    clean_ass = ass_path.replace("\\", "/").replace(":", "\\:")
    banner = spec["hook_banner"].replace("'", "").replace(":", " -")[:38]
    bgm_wav = os.path.join(BGM_DIR, f"{spec.get('bgm', 'editorial')}.wav")
    by = th["banner_y"]
    br, bg, bb = th["banner_col"]
    b_hex = f"0x{br:02x}{bg:02x}{bb:02x}@0.90"

    ff_font = (FONT_IMP or "").replace("\\", "/").replace(":", "\\:")
    font_arg = f"fontfile='{ff_font}':" if ff_font else ""
    ass_part = "" if spec.get("kinetic_captions") else f",ass='{clean_ass}'"
    if spec.get("hide_hook_banner"):
        v_filter = f"[0:v]null{ass_part}[v]" if ass_part else "[0:v]copy[v]"
    else:
        v_filter = (
            f"[0:v]drawbox=x=50:y={by}:w=980:h=105:color={b_hex}:t=fill:enable='between(t,0,2.8)',"
            f"drawtext={font_arg}text='{banner}':fontsize=44:fontcolor=#FFD700:x=(w-text_w)/2:y={by+28}:enable='between(t,0,2.8)'"
            f"{ass_part}[v]"
        )
    # Dynamic audio ducking via sidechaincompress + 48kHz stereo/mono clean loudnorm
    a_filter = (
        f"[1:a]volume=1.35,asplit=2[vo_sc][vo_mix];"
        f"[2:a]volume=0.22[bg_raw];"
        f"[bg_raw][vo_sc]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=250[bg_duck];"
        f"[3:a]volume=0.30[sx];"
        f"[vo_mix][bg_duck][sx]amix=inputs=3:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.0:LRA=9[a]"
    )

    m_res = subprocess.run([
        FFMPEG, "-y", "-i", silent_mp4, "-i", voice_wav, "-stream_loop", "-1", "-i", bgm_wav, "-i", sfx_wav,
        "-filter_complex", f"{v_filter};{a_filter}",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", "30", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-t", f"{dur:.2f}", final_mp4
    ], capture_output=True, text=True)
    if m_res.returncode != 0 or not os.path.exists(final_mp4):
        raise RuntimeError(f"Final mux failed ({m_res.returncode}): {m_res.stderr[-400:]}")

    clean_voice_dst = f"{os.path.splitext(final_mp4)[0]}_clean_voice.wav"
    subprocess.run([FFMPEG, "-y", "-i", voice_wav, "-ar", "16000", "-ac", "1", clean_voice_dst], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for tmp in [silent_mp4, voice_wav, sfx_wav, ass_path]:
        if os.path.exists(tmp): os.remove(tmp)

    print(f"GENERATED_VIDEO: {final_mp4} ({dur:.2f}s) [Template: {tpl_name}]")
    return final_mp4

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True, help="Path to episode JSON spec")
    args = parser.parse_args()
    asyncio.run(build_episode(args.spec))
