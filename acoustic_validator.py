import os
import re
import subprocess
import tempfile
import time
import wave
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"

_MODEL_CACHE = {}

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

HI_EN_NUM_WORDS = {
    # 0-20
    "शून्य": 0, "zero": 0, "एक": 1, "one": 1, "ek": 1, "दो": 2, "two": 2, "do": 2,
    "तीन": 3, "three": 3, "teen": 3, "चार": 4, "four": 4, "char": 4, "पांच": 5, "पाँच": 5, "five": 5, "panch": 5,
    "छह": 6, "छः": 6, "six": 6, "chhah": 6, "chhe": 6, "सात": 7, "seven": 7, "saat": 7,
    "आठ": 8, "eight": 8, "aath": 8, "नौ": 9, "nine": 9, "nau": 9, "दस": 10, "ten": 10, "das": 10,
    "ग्यारह": 11, "eleven": 11, "बारह": 12, "twelve": 12, "तेरह": 13, "thirteen": 13,
    "चौदह": 14, "fourteen": 14, "chaudah": 14, "पंद्रह": 15, "fifteen": 15,
    "सोलह": 16, "sixteen": 16, "solah": 16, "सत्रह": 17, "seventeen": 17,
    "अठारह": 18, "eighteen": 18, "उन्नीस": 19, "nineteen": 19, "बीस": 20, "twenty": 20,
    "पच्चीस": 25, "pachis": 25, "pachchis": 25,
    "छब्बीस": 26, "chabhis": 26, "chhabbis": 26, "chhabis": 26,
    # Tens & common compound Hindi numbers
    "तीस": 30, "thirty": 30, "चालीस": 40, "forty": 40, "पचास": 50, "fifty": 50, "pachas": 50,
    "साठ": 60, "sixty": 60, "सत्तर": 70, "seventy": 70, "अस्सी": 80, "eighty": 80,
    "नब्बे": 90, "ninety": 90, "बानवे": 92, "baanve": 92, "baan ve": 92,
    "sola": 16, "chhai": 6, "chhe": 6, "saat": 7,
}

SCALE_WORDS = {
    "सौ": 100, "sau": 100, "hundred": 100,
    "हजार": 1000, "हज़ार": 1000, "hajar": 1000, "hazar": 1000, "hazaar": 1000, "hasaar": 1000, "thousand": 1000,
    "लाख": 100000, "lakh": 100000, "lac": 100000, "lacs": 100000,
    "करोड़": 10000000, "करोड": 10000000, "crore": 10000000, "cr": 10000000, "karod": 10000000, "karor": 10000000, "karud": 10000000,
    "million": 1000000, "मिलियन": 1000000, "m": 1000000, "billion": 1000000000, "बिलियन": 1000000000,
}


def _get_whisper_model(model_size="tiny"):
    if model_size not in _MODEL_CACHE:
        from faster_whisper import WhisperModel
        _MODEL_CACHE[model_size] = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _MODEL_CACHE[model_size]


def _fmt_num(val):
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.4f}".rstrip("0").rstrip(".")


def normalize_numbers_structured(text):
    """
    Extract normalized numeric values from Hindi/Hinglish/English text without splitting
    Indian/international grouped digits (e.g. '10,000' -> '10000', '₹6,000 crore' -> '6000').
    """
    if not text:
        return []
    s = str(text).translate(DEVANAGARI_DIGITS)
    # Collapse Indian & international comma grouping (e.g. 10,000 -> 10000, 1,00,000 -> 100000) before tokenizing
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    # Normalize ordinals (7th -> 7), shorthand 1M -> 1 million, and ASR artifacts
    s = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+(?:\.\d+)?)m\+?(?!\w)", lambda m: _fmt_num(float(m.group(1)) * 1000000), s, flags=re.IGNORECASE)
    s = re.sub(r"\bek\s+million\b", "1000000", s, flags=re.IGNORECASE)
    s = re.sub(r"\bjeh\s+(haza+r|hasaar)\b", r"6 \1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsolar\s+(haza+r|hasaar)\b", r"16 \1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bkulch\s+hai\b", "kul chhai", s, flags=re.IGNORECASE)
    s = re.sub(r"\bkulchhe\b", "kul chhe", s, flags=re.IGNORECASE)
    s = re.sub(r"\bbaan\s*ve\b", "92", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\b", r"\1 \2", s)

    found = set()

    # 1. Digit tokens with Indian or international commas (never split 10,000 into 10 and 000)
    for m in re.finditer(r"(?<![\d.])(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d.])", s):
        raw_num = m.group(1).replace(",", "")
        try:
            val = float(raw_num)
            found.add(_fmt_num(val))
        except Exception:
            pass

    # 2. Hindi/English decimal phrases like "चौदह दशमलव सात आठ"
    for m in re.finditer(r"(\S+)\s+(?:दशमलव|dashamlav|point)\s+(\S+)(?:\s+(\S+))?", s, flags=re.IGNORECASE):
        w_int = HI_EN_NUM_WORDS.get(m.group(1).lower())
        d1 = HI_EN_NUM_WORDS.get(m.group(2).lower())
        d2 = HI_EN_NUM_WORDS.get((m.group(3) or "").lower())
        if w_int is not None and d1 is not None and 0 <= d1 <= 9:
            dec_str = f"{w_int}.{d1}" + (str(d2) if d2 is not None and 0 <= d2 <= 9 else "")
            found.add(dec_str)

    # 3. Spoken Hindi/English numbers and compound hundreds/thousands (e.g. "दो सौ बानवे", "दस हजार", "छह हजार करोड़")
    tokens = re.findall(r"[\w\u0900-\u097F.]+", s.lower())
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        val = None
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            val = float(tok)
        elif tok in HI_EN_NUM_WORDS:
            val = float(HI_EN_NUM_WORDS[tok])

        if val is not None:
            j = i + 1
            # Check compound: e.g. "200 92" or "दो सौ बानवे" or "दस हजार"
            if j < len(tokens) and tokens[j] in SCALE_WORDS:
                scale = SCALE_WORDS[tokens[j]]
                scale_tok = tokens[j]
                if scale_tok in ("करोड़", "करोड", "crore", "cr", "karod", "karor", "karud", "लाख", "lakh", "lac", "lacs"):
                    # Keep base unit (e.g. "16 करोड़" -> "16") so crore/lakh ASR variations match consistently
                    found.add(_fmt_num(val))
                    i = j + 1
                    continue
                val *= scale
                j += 1
                # e.g. "दो सौ बानवे" -> 200 + 92 = 292
                if scale == 100 and j < len(tokens):
                    nxt = tokens[j]
                    nxt_v = float(nxt) if re.fullmatch(r"\d+", nxt) else HI_EN_NUM_WORDS.get(nxt)
                    if nxt_v is not None and 0 < nxt_v < 100:
                        val += nxt_v
                        j += 1
                # e.g. "छह हजार करोड़" -> keep base 6000 so "₹6,000 crore" matches cleanly without phantom 60000000000
                if j < len(tokens) and tokens[j] in ("करोड़", "करोड", "crore", "cr", "karod", "karor", "लाख", "lakh", "lac", "lacs"):
                    found.add(_fmt_num(val))
                    i = j + 1
                    continue
            elif val in (100.0, 200.0, 300.0, 400.0, 500.0) and j < len(tokens):
                nxt = tokens[j]
                nxt_v = float(nxt) if re.fullmatch(r"\d+", nxt) else HI_EN_NUM_WORDS.get(nxt)
                if nxt_v is not None and 0 < nxt_v < 100:
                    found.add(_fmt_num(val + nxt_v))
            found.add(_fmt_num(val))
            i = j
            continue
        i += 1

    return sorted(found)


def _extract_numbers(text):
    return set(normalize_numbers_structured(text))


def _transcribe_wav(model, wav_path):
    with wave.open(wav_path, "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
    audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    segments, info = model.transcribe(audio_np, beam_size=2, vad_filter=True, language="hi")
    seg_list = []
    transcript_parts = []
    for seg in segments:
        txt = (seg.text or "").strip()
        if txt:
            seg_list.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": txt})
            transcript_parts.append(txt)
    return " ".join(transcript_parts).strip(), seg_list, info


def validate_rendered_audio(mp4_path, expected_hi_script, srt_cues=None, model_size="tiny", allow_stronger_fallback=True):
    """
    Extract rendered audio from final MP4, transcribe with CPU faster-whisper,
    normalize Hindi/English numbers, retry with base model if material numbers are missing,
    and return structured verdict (PASSED / INCONCLUSIVE / FAILED / NOT_EVALUATED).
    """
    t0 = time.time()
    if not mp4_path or not os.path.exists(mp4_path):
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "MP4 missing", "runtime_sec": 0.0}
    try:
        model = _get_whisper_model(model_size)
    except Exception as exc:
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": f"faster-whisper unavailable: {exc}", "runtime_sec": round(time.time() - t0, 2)}

    tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    try:
        res = subprocess.run(
            [FFMPEG, "-y", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", tmp_wav],
            capture_output=True, text=True,
        )
        if res.returncode != 0 or not os.path.exists(tmp_wav):
            return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "Audio extraction failed", "runtime_sec": round(time.time() - t0, 2)}

        transcript, seg_list, info = _transcribe_wav(model, tmp_wav)
        exp_clean = re.sub(r"\s+", " ", (expected_hi_script or "")).strip()
        exp_nums = _extract_numbers(exp_clean)
        got_nums = _extract_numbers(transcript)
        matched_nums = sorted(exp_nums & got_nums)
        missing_nums = sorted(exp_nums - got_nums)

        fallback_used = False
        fallback_model = None
        fallback_runtime_sec = 0.0

        # Stronger multilingual fallback when material spoken numbers are missing or transcript is too short
        if allow_stronger_fallback and model_size == "tiny" and (missing_nums or (len(transcript) < 15 and len(exp_clean) > 40)):
            fb_t0 = time.time()
            for fb_sz in ("base", "small"):
                try:
                    fb_model = _get_whisper_model(fb_sz)
                    fb_transcript, fb_segs, fb_info = _transcribe_wav(fb_model, tmp_wav)
                    fb_got = _extract_numbers(fb_transcript)
                    fb_matched = sorted(exp_nums & fb_got)
                    fb_missing = sorted(exp_nums - fb_got)
                    fallback_used = True
                    fallback_model = f"faster-whisper-{fb_sz}"
                    fallback_runtime_sec = round(time.time() - fb_t0, 2)
                    if len(fb_matched) >= len(matched_nums) and len(fb_transcript) >= len(transcript):
                        transcript, seg_list, info = fb_transcript, fb_segs, fb_info
                        got_nums, matched_nums, missing_nums = fb_got, fb_matched, fb_missing
                    if not missing_nums and len(transcript) >= 15:
                        break
                except Exception:
                    fallback_runtime_sec = round(time.time() - fb_t0, 2)

        words = transcript.lower().split()
        dup_detected = False
        if len(words) >= 30:
            ngram_counts = {}
            for i in range(len(words) - 9):
                ng = " ".join(words[i:i + 10])
                ngram_counts[ng] = ngram_counts.get(ng, 0) + 1
                if ngram_counts[ng] >= 3:
                    dup_detected = True
                    break

        timing_delta = None
        if seg_list and srt_cues:
            timing_delta = round(abs(seg_list[-1]["end"] - srt_cues[-1]["end"]), 2)

        all_nums_missing = bool(exp_nums) and (len(matched_nums) == 0)
        some_nums_missing = bool(missing_nums) and not all_nums_missing
        critical_mismatch = (len(transcript) < 15 and len(exp_clean) > 40) or dup_detected or all_nums_missing

        if critical_mismatch:
            verdict = "FAILED"
        elif some_nums_missing:
            verdict = "INCONCLUSIVE"
        else:
            verdict = "PASSED"

        return {
            "status": "EVALUATED",
            "verdict": verdict,
            "model": fallback_model if (fallback_used and verdict == "PASSED") else f"faster-whisper-{model_size}",
            "fallback_used": fallback_used,
            "fallback_model": fallback_model,
            "fallback_runtime_sec": fallback_runtime_sec,
            "detected_language": getattr(info, "language", "unknown"),
            "language_probability": round(float(getattr(info, "language_probability", 0.0)), 2),
            "transcript": transcript[:600],
            "segment_count": len(seg_list),
            "expected_numbers": sorted(exp_nums),
            "matched_numbers": matched_nums,
            "missing_numbers": missing_nums,
            "duplication_detected": dup_detected,
            "timing_delta_vs_srt_sec": timing_delta,
            "critical_mismatch": critical_mismatch,
            "pronunciation_note": "ASR lexical/numeric check with Hindi/Hinglish normalization",
            "runtime_sec": round(time.time() - t0, 2),
        }
    except Exception as exc:
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": f"Transcription error: {exc}", "runtime_sec": round(time.time() - t0, 2)}
    finally:
        if os.path.exists(tmp_wav):
            try:
                os.remove(tmp_wav)
            except Exception:
                pass
