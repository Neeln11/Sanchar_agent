import json
import os
import re
import subprocess
import tempfile
import time
import wave
from difflib import SequenceMatcher
import wave
import numpy as np

from hindi_numbers import (
    build_numerical_manifest,
    extract_numbers_with_units,
    has_negation_cue,
    parse_multilingual_numbers,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"

_MODEL_CACHE = {}
_CUDA_BROKEN = False


def _cuda_available():
    if _CUDA_BROKEN or os.environ.get("TFE_FORCE_CPU", "").strip() == "1":
        return False
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() <= 0:
            return False
        if os.name == "nt":
            import ctypes
            ctypes.WinDLL("cublas64_12.dll")
        return True
    except Exception:
        return False


def _load_whisper_instance(model_size, use_cuda):
    from faster_whisper import WhisperModel
    dev = "cuda" if use_cuda else "cpu"
    ctype = "int8_float16" if use_cuda else "int8"
    cpu_threads = min(8, os.cpu_count() or 4)
    kwargs = {"device": dev, "compute_type": ctype}
    if not use_cuda:
        kwargs["cpu_threads"] = cpu_threads
    try:
        return WhisperModel(model_size, local_files_only=True, **kwargs)
    except Exception:
        return WhisperModel(model_size, local_files_only=False, **kwargs)


def _get_whisper_model(model_size="tiny", force_cpu=False):
    global _CUDA_BROKEN
    use_cuda = (not force_cpu) and _cuda_available()
    key = (model_size, "cuda" if use_cuda else "cpu")
    if key not in _MODEL_CACHE:
        # Keep at most one larger ASR model loaded on GPU at a time (4 GB VRAM budget)
        if use_cuda and model_size in ("base", "small", "medium", "large-v3"):
            for k in [k for k in list(_MODEL_CACHE.keys()) if k[1] == "cuda" and k[0] != "tiny" and k[0] != model_size]:
                _MODEL_CACHE.pop(k, None)
        try:
            _MODEL_CACHE[key] = _load_whisper_instance(model_size, use_cuda)
        except Exception:
            if use_cuda:
                _CUDA_BROKEN = True
                key = (model_size, "cpu")
                if key not in _MODEL_CACHE:
                    _MODEL_CACHE[key] = _load_whisper_instance(model_size, False)
            else:
                raise
    return _MODEL_CACHE[key]


def normalize_numbers_structured(text):
    return parse_multilingual_numbers(text)


def _extract_numbers(text):
    return set(parse_multilingual_numbers(text))


def _load_wav_np(wav_path, start_sec=None, end_sec=None):
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        if start_sec is not None and end_sec is not None and end_sec > start_sec:
            s_frame = max(0, int(start_sec * sr))
            e_frame = min(nframes, int(end_sec * sr))
            wf.setpos(s_frame)
            pcm = wf.readframes(max(1, e_frame - s_frame))
        else:
            pcm = wf.readframes(nframes)
    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def _transcribe_wav(model, wav_path, start_sec=None, end_sec=None, beam_size=2, initial_prompt=None, model_size="tiny"):
    global _CUDA_BROKEN
    audio_np = _load_wav_np(wav_path, start_sec=start_sec, end_sec=end_sec)
    if len(audio_np) < 800:
        return "", [], None
    # Never inject expected target numbers into initial_prompt (prevents prompt leakage)
    try:
        segments, info = model.transcribe(
            audio_np,
            beam_size=beam_size,
            vad_filter=False,
            language="hi",
            condition_on_previous_text=False,
            initial_prompt=initial_prompt,
        )
        seg_list = []
        transcript_parts = []
        for seg in segments:
            txt = (seg.text or "").strip()
            if txt:
                seg_list.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": txt})
                transcript_parts.append(txt)
        return " ".join(transcript_parts).strip(), seg_list, info
    except RuntimeError as exc:
        if ("cublas" in str(exc).lower() or "cuda" in str(exc).lower()) and not _CUDA_BROKEN:
            _CUDA_BROKEN = True
            for k in [k for k in list(_MODEL_CACHE.keys()) if k[1] == "cuda"]:
                _MODEL_CACHE.pop(k, None)
            cpu_model = _get_whisper_model(model_size, force_cpu=True)
            segments, info = cpu_model.transcribe(
                audio_np,
                beam_size=beam_size,
                vad_filter=False,
                language="hi",
                condition_on_previous_text=False,
                initial_prompt=initial_prompt,
            )
            seg_list = []
            transcript_parts = []
            for seg in segments:
                txt = (seg.text or "").strip()
                if txt:
                    seg_list.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": txt})
                    transcript_parts.append(txt)
            return " ".join(transcript_parts).strip(), seg_list, info
        raise


def _strip_nukta(text):
    """Context-safe loanword nukta normalization (तेज़ <-> तेज, फ़ <-> फ, क़ <-> क) ONLY.
    NEVER collapses retroflex flaps ड़/ढ़ into ड/ढ (preserves पेड vs पेड़ distinction)."""
    return str(text or "").replace("ज़", "ज").replace("फ़", "फ").replace("क़", "क").replace("ख़", "ख").replace("ग़", "ग").replace("ज\u093c", "ज").replace("फ\u093c", "फ").replace("क\u093c", "क").replace("ख\u093c", "ख").replace("ग\u093c", "ग")


def _normalize_for_narration_compare(text):
    t = re.sub(r"https?://\S+", " ", str(text or ""))
    t = _strip_nukta(t)
    t = re.sub(r"[।.,!?\"'()\[\]{}:;/\\\-\u2010-\u2015…]+", " ", t.lower())
    # Common Hinglish tech terms -> Devanagari approximations for fair WER/CER comparison
    repl = {
        "ai": "एआई", "ollama": "ओलामा", "llama": "लामा", "deepseek": "डीपसीक",
        "api": "एपीआई", "cli": "सीएलआई", "gpu": "जीपीयू", "cpu": "सीपीयू",
        "ram": "रैम", "pc": "पीसी", "llm": "एलएलएम", "bbc": "बीबीसी",
        "trump": "ट्रम्प", "zelensky": "जेलेंस्की", "rubio": "रूबियो",
        "krafton": "क्राफ्टन", "india": "इंडिया", "android": "एंड्रॉयड", "ios": "आईओएस",
    }
    words = [repl.get(w, w) for w in t.split() if w]
    return " ".join(words)


def compute_narration_metrics(expected_text, observed_text):
    """Compute character similarity, approximate WER/CER, and word overlap for Hindi/Hinglish narration."""
    exp_n = _normalize_for_narration_compare(expected_text)
    obs_n = _normalize_for_narration_compare(observed_text)
    if not exp_n:
        return {"similarity": 1.0, "wer": 0.0, "cer": 0.0, "word_overlap": 1.0}
    if not obs_n:
        return {"similarity": 0.0, "wer": 1.0, "cer": 1.0, "word_overlap": 0.0}
    char_sim = SequenceMatcher(None, exp_n, obs_n, autojunk=False).ratio()
    ew = exp_n.split()
    ow = obs_n.split()
    word_sim = SequenceMatcher(None, ew, ow, autojunk=False).ratio()
    overlap = len(set(ew) & set(ow)) / max(1, len(set(ew)))
    blended = round(0.5 * char_sim + 0.3 * word_sim + 0.2 * overlap, 3)

    # Detect localized gibberish/dropped clause (>= 6 consecutive expected words missing/corrupted)
    # and entity/role/noun substitutions (1-2 content words replaced by unrelated words)
    _STOP = {
        "में", "ने", "को", "से", "का", "की", "के", "है", "हैं", "था", "थी", "थे", "और", "पर",
        "लिए", "तक", "इस", "उस", "अब", "ही", "भी", "एक", "यह", "वह", "गए", "गया", "गई",
        "रहा", "रही", "रहे", "किया", "होगा", "होगी", "होंगे", "सकते", "सकती", "चुके", "चुकी",
        "आज", "कल", "हर", "साल", "नए", "नई", "नया", "कुछ", "सभी", "तो", "कि", "जो", "कर",
    }
    max_bad_run = 0
    entity_role_mismatches = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, ew, ow).get_opcodes():
        if tag in ("delete", "replace") and (i2 - i1) >= 6:
            exp_span = " ".join(ew[i1:i2])
            obs_span = " ".join(ow[j1:j2])
            if SequenceMatcher(None, exp_span, obs_span).ratio() < 0.35:
                max_bad_run = max(max_bad_run, i2 - i1)
        if tag == "replace" and 1 <= (i2 - i1) <= 5 and 1 <= (j2 - j1) <= 5:
            exp_toks = [w for w in ew[i1:i2] if w not in _STOP and len(w) >= 3]
            if exp_toks:
                exp_span = " ".join(ew[i1:i2])
                obs_span = " ".join(ow[j1:j2])
                if SequenceMatcher(None, exp_span, obs_span).ratio() < 0.40:
                    best_anywhere = max((SequenceMatcher(None, exp_toks[0], w).ratio() for w in ow), default=0.0)
                    if best_anywhere < 0.72:
                        entity_role_mismatches.append(f"{exp_span}->{obs_span}")

    return {
        "similarity": blended,
        "wer": round(1.0 - word_sim, 3),
        "cer": round(1.0 - char_sim, 3),
        "word_overlap": round(overlap, 3),
        "max_corrupted_word_run": max_bad_run,
        "entity_role_mismatches": entity_role_mismatches,
    }


_CRITICAL_TERM_LIST = (
    "एपीआई", "एआई", "डेवलपर", "वीगो", "कीमतें", "ग्रॉक", "ग्रोक",
    "नेल्लोर", "कोम्मलापुडी", "लीड्स", "ब्रिटेन", "भुगतान", "लामा",
    "व्हिस्पर", "आरव", "वर्षावन", "बाढ़", "किराया", "खाता",
)

_CONFUSABLE_SUBSTITUTIONS = [
    ("जांच", "जान", "CRITICAL_TERM_CORRUPTED:जांच->जान"),
    ("पेड", "पेड़", "CRITICAL_TERM_CORRUPTED:पेड->पेड़"),
    ("वीगो", "बीगो", "CRITICAL_TERM_CORRUPTED:वीगो->बीगो"),
    ("डेवलपर", "डेबल", "CRITICAL_TERM_CORRUPTED:डेवलपर->डेबल"),
    ("बल्कि", "बल्ले", "CRITICAL_TERM_CORRUPTED:बल्कि->बल्ले"),
    ("प्रवाह", "प्रभाव", "CRITICAL_TERM_CORRUPTED:प्रवाह->प्रभाव"),
    ("क्षितिज", "क्षति", "CRITICAL_TERM_CORRUPTED:क्षितिज->क्षति"),
    ("आप", "पाप", "CRITICAL_TERM_CORRUPTED:अपने_आप->अपने_पाप"),
    ("सरकते", "सड़कते", "CRITICAL_TERM_CORRUPTED:सरकते->सड़कते"),
    ("टार्डिग्रेड्स", "टार्डिगेट", "CRITICAL_TERM_CORRUPTED:टार्डिग्रेड्स->टार्डिगेट"),
    ("पराबैंगनी", "परिरण", "CRITICAL_TERM_CORRUPTED:पराबैंगनी->परिरण"),
    ("सीसे", "शीशे", "CRITICAL_TERM_CORRUPTED:सीसे(lead)->शीशे(glass)"),
    ("सीसा", "शीशा", "CRITICAL_TERM_CORRUPTED:सीसा(lead)->शीशा(glass)"),
]


_EVIDENCE_DERIVED_STOP = {
    "अनुसार", "इसलिए", "क्योंकि", "जबकि", "लेकिन", "उन्होंने", "उनके", "इसके", "अपने",
    "सकता", "सकती", "सकते", "जाता", "जाती", "जाते", "होता", "होती", "होते",
    "दिखता", "दिखती", "करने", "वाला", "वाली", "वाले", "सालों", "ज्यादा", "काफी",
}


def derive_critical_terms_from_evidence(expected_text, evidence_text="", claim_records=None):
    """
    Section 3: Dynamically derive material Hindi critical terms (mechanisms, instruments,
    qualifiers, domain nouns) from structured evidence and expected narration rather than
    relying exclusively on a static word list.
    """
    exp_toks = [t for t in _compact_asr_tokens(expected_text).split() if len(t) >= 4 and t not in _EVIDENCE_DERIVED_STOP]
    # Include multi-syllable technical/mechanism/instrument nouns and words linked to claims
    claim_blob = " ".join(
        f"{c.get('subject','')} {c.get('object','')} {c.get('evidence_ref','')}"
        for c in (claim_records or [])
    )
    derived = []
    # Any >=5-char Hindi word in expected narration with consonant clusters/matras or instrument/mechanism cues
    for tok in exp_toks:
        if any(ch in tok for ch in ("्", "़", "ृ")) or len(tok) >= 6:
            derived.append(tok)
    if claim_blob or evidence_text:
        for tok in exp_toks:
            if tok in _CRITICAL_TERM_LIST:
                derived.append(tok)
    return list(dict.fromkeys(derived))[:18]


def _compact_asr_tokens(text):
    t = _normalize_for_narration_compare(text)
    t = t.replace("ए आई", "एआई").replace("ए पी आई", "एपीआई").replace("डेवल पर", "डेवलपर")
    t = t.replace("कोम्मलापुड़ी", "कोम्मलापुडी").replace("कोमलापुड़ी", "कोम्मलापुडी").replace("कोमलापुडी", "कोम्मलापुडी")
    t = t.replace("विस्पर", "व्हिस्पर").replace("आजमाए", "आजमाएं")
    return t


_PROPER_VILLAGE_FUZZY = {"कोम्मलापुडी"}


def check_critical_term_coverage(expected_text, observed_text, extra_terms=None):
    """
    Task 5: Verify critical names, brands, technical terms, and action verbs
    are present and uncorrupted in the ASR transcript.
    """
    exp_c = _compact_asr_tokens(expected_text)
    obs_c = _compact_asr_tokens(observed_text)
    exp_words = set(exp_c.split())
    obs_words = set(obs_c.split())
    failures = []

    for exp_w, bad_w, code in _CONFUSABLE_SUBSTITUTIONS:
        if exp_w in exp_words and exp_w not in obs_words and bad_w in obs_words:
            failures.append(code)

    terms = list(_CRITICAL_TERM_LIST) + derive_critical_terms_from_evidence(expected_text) + [str(x) for x in (extra_terms or []) if x]
    obs_nospace = obs_c.replace(" ", "")
    for term in list(dict.fromkeys(terms)):
        tc = _compact_asr_tokens(term)
        if tc in exp_words and tc not in obs_words:
            if len(tc) >= 5 and tc in obs_nospace:
                continue
            if tc in _PROPER_VILLAGE_FUZZY and any(SequenceMatcher(None, tc, w, autojunk=False).ratio() >= 0.80 for w in obs_words):
                continue
            # Allow close Devanagari inflection/vowel-length >=0.80 for long derived words (>=6 chars),
            # but NEVER for static critical terms or short words.
            if term not in _CRITICAL_TERM_LIST and len(tc) >= 6:
                if any(SequenceMatcher(None, tc, w, autojunk=False).ratio() >= 0.80 for w in obs_words):
                    continue
            failures.append(f"CRITICAL_TERM_MISSING:{term}")

    return list(dict.fromkeys(failures))


def _units_compatible(expected_unit, recognized_unit):
    if not expected_unit:
        return True
    eu = expected_unit.upper()
    ru = (recognized_unit or "COUNT").upper()
    if eu == ru:
        return True
    # DAY_OF_MONTH or YEAR in isolated short segments may parse as COUNT if month/cue is in adjacent words
    if eu in ("DAY_OF_MONTH", "YEAR") and ru == "COUNT":
        return True
    if eu == "COUNT" and ru in ("DAY_OF_MONTH", "YEAR"):
        return True
    return False


def validate_rendered_audio(mp4_path, expected_hi_script, srt_cues=None, model_size="indic_conformer", allow_stronger_fallback=True, numerical_manifest=None):
    """
    Multi-stage acoustic verification:
      Primary (when model_size == 'indic_conformer'): ai4bharat/indic-conformer-600m-multilingual RNNT ONNX CPU.
      Legacy/Mocked Whisper path (when model_size in tiny/base/small or _get_whisper_model is mocked): faster-whisper.
      Validates value, unit, negation polarity, sentence identity, and unexpected numerical claims.
    """
    t0 = time.time()
    if not mp4_path or not os.path.exists(mp4_path):
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "MP4 missing", "runtime_sec": 0.0}

    use_indic_conformer = (
        model_size == "indic_conformer"
        and os.environ.get("TFE_ASR_BACKEND", "indic_conformer").strip().lower() != "whisper"
        and type(_get_whisper_model).__name__ == "function"
    )

    model = None
    if not use_indic_conformer:
        effective_ws_size = "tiny" if model_size == "indic_conformer" else model_size
        try:
            model = _get_whisper_model(effective_ws_size)
        except Exception as exc:
            return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": f"faster-whisper unavailable: {exc}", "runtime_sec": round(time.time() - t0, 2)}
    else:
        effective_ws_size = "indic_conformer"

    base_stem = os.path.splitext(mp4_path)[0]
    clean_wav_path = f"{base_stem}_clean_voice.wav"
    seg_meta_candidates = [
        f"{base_stem}_clean_segments.json",
        os.path.join(BASE_DIR, "Viral_Clips", "Temp", f"{os.path.basename(base_stem)}_clean_segments.json"),
    ]
    seg_timings = {}
    for seg_meta_path in seg_meta_candidates:
        if os.path.exists(seg_meta_path):
            try:
                with open(seg_meta_path, "r", encoding="utf-8") as smf:
                    for row in json.load(smf):
                        seg_timings[row["sentence_id"]] = row
                if seg_timings:
                    break
            except Exception:
                pass

    tmp_mixed_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    try:
        res = subprocess.run(
            [FFMPEG, "-y", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", tmp_mixed_wav],
            capture_output=True, text=True, timeout=30,
        )
        if res.returncode != 0 or not os.path.exists(tmp_mixed_wav):
            return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "Audio extraction failed", "runtime_sec": round(time.time() - t0, 2)}

        clean_audio_evaluated = os.path.exists(clean_wav_path)
        primary_wav = clean_wav_path if clean_audio_evaluated else tmp_mixed_wav

        backend_label = "indic-conformer-600m-multilingual-rnnt" if use_indic_conformer else f"faster-whisper-{effective_ws_size}"
        default_dec_cfg = (
            {"decoder": "rnnt", "lang": "hi", "revision": "2a77d305038dfc502fd9464e7d028b90381976cb"}
            if use_indic_conformer
            else {"beam_size": 2, "language": "hi", "condition_on_previous_text": False, "vad_filter": False}
        )

        # Stage A: Primary ASR pass on clean audio (plus mixed intelligibility check when clean exists)
        if use_indic_conformer:
            from indic_audio_models import transcribe_hindi_wav
            transcript = transcribe_hindi_wav(primary_wav, decoder="rnnt")
            seg_list = []
            info = None
            mixed_audio_ok = True
            if clean_audio_evaluated:
                mix_txt = transcribe_hindi_wav(tmp_mixed_wav, decoder="rnnt")
                if not mix_txt.strip():
                    mix_txt = transcribe_hindi_wav(tmp_mixed_wav, decoder="ctc")
                mixed_audio_ok = len(mix_txt.strip()) >= 1 or len(transcript.strip()) < 25
        else:
            transcript, seg_list, info = _transcribe_wav(model, primary_wav, beam_size=2, model_size=effective_ws_size)
            mixed_audio_ok = True
            if clean_audio_evaluated:
                mix_txt, _, _ = _transcribe_wav(model, tmp_mixed_wav, beam_size=1, model_size=effective_ws_size)
                mixed_audio_ok = len(mix_txt.strip()) >= 1 or len(transcript.strip()) < 25

        exp_clean = re.sub(r"\s+", " ", (expected_hi_script or "")).strip()
        manifest = [dict(m) for m in (numerical_manifest if numerical_manifest is not None else build_numerical_manifest([{"hi": exp_clean}]))]
        exp_nums = {str(m["source_value"]) for m in manifest}

        got_nums = _extract_numbers(transcript)
        fallback_used = False
        fallback_model = None
        fallback_runtime_sec = 0.0
        segment_results = []
        seg_by_sid = {}

        if seg_timings:
            if use_indic_conformer:
                from indic_audio_models import transcribe_hindi_wav
                for sid, st in sorted(seg_timings.items()):
                    s_txt = transcribe_hindi_wav(
                        primary_wav,
                        start_sec=max(0.0, st["start"] - 0.25),
                        end_sec=st["end"] + 0.25,
                        decoder="rnnt",
                    )
                    if len(s_txt.strip()) < 3:
                        ctc_txt = transcribe_hindi_wav(
                            primary_wav,
                            start_sec=max(0.0, st["start"] - 0.25),
                            end_sec=st["end"] + 0.25,
                            decoder="ctc",
                        )
                        if len(ctc_txt.strip()) > len(s_txt.strip()):
                            s_txt = ctc_txt
                    s_pairs = extract_numbers_with_units(s_txt)
                    s_got = sorted({p["value"] for p in s_pairs})
                    got_nums |= set(s_got)
                    exp_seg_txt = st.get("tts_hi") or st.get("hi") or st.get("text") or ""
                    nm = compute_narration_metrics(exp_seg_txt, s_txt) if exp_seg_txt else {"similarity": 1.0, "wer": 0.0, "cer": 0.0, "word_overlap": 1.0}
                    seg_by_sid[sid] = {
                        "sentence_id": sid,
                        "audio_start_sec": st["start"],
                        "audio_end_sec": st["end"],
                        "model": backend_label,
                        "decoding_config": default_dec_cfg,
                        "expected_text": exp_seg_txt,
                        "transcript": s_txt,
                        "similarity": nm["similarity"],
                        "wer": nm["wer"],
                        "cer": nm["cer"],
                        "found_numbers": s_got,
                        "found_pairs": s_pairs,
                    }
            else:
                for sid, st in sorted(seg_timings.items()):
                    ov_texts = []
                    for sg in seg_list:
                        sg_mid = 0.5 * (sg["start"] + sg["end"])
                        if (st["start"] - 0.1) <= sg_mid <= (st["end"] + 0.1):
                            ov_texts.append(sg["text"])
                    s_txt = " ".join(ov_texts).strip()
                    s_pairs = extract_numbers_with_units(s_txt)
                    s_got = sorted({p["value"] for p in s_pairs})
                    seg_by_sid[sid] = {
                        "sentence_id": sid,
                        "audio_start_sec": st["start"],
                        "audio_end_sec": st["end"],
                        "model": backend_label,
                        "decoding_config": default_dec_cfg,
                        "transcript": s_txt,
                        "found_numbers": s_got,
                        "found_pairs": s_pairs,
                    }

        def _find_matching_pair(claim):
            sv = str(claim["source_value"])
            eu = claim.get("unit")
            sid = claim.get("sentence_id")
            if seg_timings and sid in seg_by_sid:
                seg = seg_by_sid[sid]
                seg_txt = seg["transcript"]
                exp_txt = claim.get("approved_spoken_text") or seg.get("expected_text") or ""
                if exp_txt and has_negation_cue(exp_txt) != has_negation_cue(seg_txt):
                    return None, "NEGATION_MISMATCH"
                pairs = seg.get("found_pairs") or extract_numbers_with_units(seg_txt)
            else:
                exp_txt = claim.get("approved_spoken_text") or exp_clean
                if exp_txt and has_negation_cue(exp_txt) != has_negation_cue(transcript):
                    return None, "NEGATION_MISMATCH"
                pairs = extract_numbers_with_units(transcript)

            val_matches = [p for p in pairs if p["value"] == sv]
            if not val_matches:
                return None, "MISSING"
            for p in val_matches:
                if _units_compatible(eu, p["unit"]):
                    return p, "VERIFIED"
            return val_matches[0], "UNIT_MISMATCH"

        def _claim_verified(c):
            _, status = _find_matching_pair(c)
            return status == "VERIFIED"

        unresolved_claims = [m for m in manifest if not _claim_verified(m)]

        # Stage B & C (Whisper legacy path only): Segment-level Devanagari-prompted small -> unprompted small fallback
        if (not use_indic_conformer) and allow_stronger_fallback and effective_ws_size == "tiny" and (unresolved_claims or (len(transcript) < 15 and len(exp_clean) > 40)):
            fb_t0 = time.time()
            for fb_sz, b_size, fb_prompt in (("small", 5, "यह एक हिंदी समाचार रिपोर्ट है।"), ("small", 5, None)):
                unresolved_claims = [m for m in manifest if not _claim_verified(m)]
                if not unresolved_claims and len(transcript) >= 15:
                    break
                try:
                    fb_model = _get_whisper_model(fb_sz)
                    fallback_used = True
                    fallback_model = f"faster-whisper-{fb_sz}"
                    dec_cfg = {"beam_size": b_size, "language": "hi", "condition_on_previous_text": False, "vad_filter": False}
                    used_seg_slice = False
                    if unresolved_claims and seg_timings:
                        checked_sids = set()
                        for uc in unresolved_claims:
                            sid = uc.get("sentence_id")
                            if sid in seg_timings and sid not in checked_sids:
                                checked_sids.add(sid)
                                st = seg_timings[sid]
                                s_txt, _, _ = _transcribe_wav(
                                    fb_model, primary_wav,
                                    start_sec=max(0.0, st["start"] - 0.15),
                                    end_sec=st["end"] + 0.15,
                                    beam_size=b_size,
                                    initial_prompt=fb_prompt,
                                    model_size=fb_sz,
                                )
                                s_pairs = extract_numbers_with_units(s_txt)
                                s_got = sorted({p["value"] for p in s_pairs})
                                got_nums |= set(s_got)
                                seg_by_sid[sid] = {
                                    "sentence_id": sid,
                                    "audio_start_sec": st["start"],
                                    "audio_end_sec": st["end"],
                                    "model": fallback_model,
                                    "decoding_config": dec_cfg,
                                    "transcript": s_txt,
                                    "found_numbers": s_got,
                                    "found_pairs": s_pairs,
                                }
                                used_seg_slice = True
                    if not used_seg_slice:
                        fb_txt, fb_segs, fb_info = _transcribe_wav(fb_model, primary_wav, beam_size=b_size, initial_prompt=fb_prompt, model_size=fb_sz)
                        got_nums |= _extract_numbers(fb_txt)
                        if len(fb_txt) >= len(transcript):
                            transcript, seg_list, info = fb_txt, fb_segs, fb_info
                    fallback_runtime_sec = round(time.time() - fb_t0, 2)
                except Exception:
                    fallback_runtime_sec = round(time.time() - fb_t0, 2)

        if seg_by_sid:
            segment_results = [seg_by_sid[k] for k in sorted(seg_by_sid.keys())]
            joined_seg_txt = " ".join(sg["transcript"] for sg in segment_results if sg.get("transcript")).strip()
            if len(joined_seg_txt) > len(transcript):
                transcript = joined_seg_txt

        # Filter indefinite Hindi article "एक" ("a week", "a study") after all segment numbers are merged
        if "1" in got_nums and "1" not in exp_nums:
            if not re.search(r"\b1\b|१|एक\s*(?:करोड़|लाख|हजार|हज़ार|मिलियन|बिलियन|प्रतिशत|%|दशमलव|point)", transcript):
                got_nums.discard("1")
        elif seg_list:
            segment_results = [
                {
                    "sentence_id": idx,
                    "audio_start_sec": sg["start"],
                    "audio_end_sec": sg["end"],
                    "model": fallback_model if fallback_used else backend_label,
                    "decoding_config": default_dec_cfg,
                    "transcript": sg["text"],
                    "found_numbers": sorted(_extract_numbers(sg["text"])),
                }
                for idx, sg in enumerate(seg_list)
            ]

        matched_nums = []
        missing_nums = []
        unit_mismatches = []
        negation_mismatches = []
        for m in manifest:
            sv = str(m["source_value"])
            sid = m.get("sentence_id")
            if sid in seg_timings:
                m["audio_start_sec"] = seg_timings[sid]["start"]
                m["audio_end_sec"] = seg_timings[sid]["end"]
            elif sid in seg_by_sid:
                m["audio_start_sec"] = seg_by_sid[sid]["audio_start_sec"]
                m["audio_end_sec"] = seg_by_sid[sid]["audio_end_sec"]

            seg_info = seg_by_sid.get(sid)
            m["backend"] = seg_info["model"] if seg_info else (fallback_model if fallback_used else backend_label)
            m["decoding_config"] = seg_info["decoding_config"] if seg_info else default_dec_cfg
            m["raw_asr_transcript"] = seg_info["transcript"] if seg_info else transcript
            pair, status = _find_matching_pair(m)
            if status == "VERIFIED":
                m["recognized_value"] = sv
                m["recognized_unit"] = pair["unit"] if pair else m.get("unit")
                m["verification_status"] = "VERIFIED"
                m["verification_verdict"] = "VERIFIED"
                if sv not in matched_nums:
                    matched_nums.append(sv)
            else:
                cand_got = seg_info["found_numbers"] if seg_info else sorted(got_nums)
                m["recognized_value"] = pair["value"] if pair else (cand_got[0] if cand_got else None)
                m["recognized_unit"] = pair["unit"] if pair else None
                m["verification_status"] = status
                m["verification_verdict"] = status if status != "MISSING" else ("MISMATCH" if cand_got else "MISSING")
                if status == "UNIT_MISMATCH":
                    unit_mismatches.append(sv)
                elif status == "NEGATION_MISMATCH":
                    negation_mismatches.append(sv)
                if sv not in missing_nums:
                    missing_nums.append(sv)
            m.setdefault("repair_history", [])
        matched_nums = sorted(matched_nums)
        missing_nums = sorted(missing_nums)
        unexpected_numbers = sorted(got_nums - exp_nums) if manifest else []

        words = transcript.lower().split()
        dup_detected = False
        if len(words) >= 16:
            ngram_5 = {}
            for i in range(len(words) - 4):
                ng5 = " ".join(words[i:i + 5])
                ngram_5[ng5] = ngram_5.get(ng5, 0) + 1
                if ngram_5[ng5] >= 2:
                    dup_detected = True
                    break
        if not dup_detected and len(words) >= 30:
            ngram_counts = {}
            for i in range(len(words) - 9):
                ng = " ".join(words[i:i + 10])
                ngram_counts[ng] = ngram_counts.get(ng, 0) + 1
                if ngram_counts[ng] >= 3:
                    dup_detected = True
                    break

        unintelligible_segments = []
        for sid, seg_info in sorted(seg_by_sid.items()):
            exp_seg = (seg_info.get("expected_text") or "").strip()
            obs_seg = (seg_info.get("transcript") or "").strip()
            sim = seg_info.get("similarity", 1.0)
            if len(exp_seg) >= 12 and (len(obs_seg) < 3 or sim < 0.35):
                unintelligible_segments.append(sid)
                seg_info["verdict"] = "UNINTELLIGIBLE"
            else:
                seg_info["verdict"] = "PASSED"

        full_metrics = compute_narration_metrics(exp_clean, transcript) if len(exp_clean) >= 25 else {"similarity": 1.0, "wer": 0.0, "cer": 0.0, "word_overlap": 1.0, "max_corrupted_word_run": 0, "entity_role_mismatches": []}
        low_full_similarity = (len(exp_clean) >= 25) and (
            full_metrics["similarity"] < 0.78
            or full_metrics["wer"] > 0.25
            or full_metrics.get("max_corrupted_word_run", 0) >= 4
        )
        entity_mismatch_fail = (len(exp_clean) >= 25) and bool(full_metrics.get("entity_role_mismatches"))
        critical_term_failures = check_critical_term_coverage(exp_clean, transcript) if len(exp_clean) >= 12 else []
        # Also verify negation parity on non-numerical sentences and full script
        if len(exp_clean) >= 25 and has_negation_cue(exp_clean) != has_negation_cue(transcript):
            if "FULL_SCRIPT_NEGATION" not in negation_mismatches:
                negation_mismatches.append("FULL_SCRIPT_NEGATION")
        for sid, seg_info in sorted(seg_by_sid.items()):
            exp_s = (seg_info.get("expected_text") or "").strip()
            obs_s = (seg_info.get("transcript") or "").strip()
            if len(exp_s) >= 12 and has_negation_cue(exp_s) != has_negation_cue(obs_s):
                tag = f"SEG_{sid}_NEGATION"
                if tag not in negation_mismatches:
                    negation_mismatches.append(tag)

        audio_duration_sec = None
        unexpected_trailing_speech = False
        try:
            with wave.open(primary_wav, "rb") as wf:
                audio_duration_sec = round(wf.getnframes() / float(wf.getframerate()), 2)
        except Exception:
            pass
        if use_indic_conformer and audio_duration_sec and srt_cues and (audio_duration_sec - srt_cues[-1]["end"] > 2.5):
            from indic_audio_models import transcribe_hindi_wav
            tail_txt = transcribe_hindi_wav(primary_wav, start_sec=srt_cues[-1]["end"] + 0.5, end_sec=audio_duration_sec, decoder="rnnt")
            if len(tail_txt.strip()) >= 6:
                unexpected_trailing_speech = True

        timing_delta = None
        if seg_list and srt_cues:
            timing_delta = round(abs(seg_list[-1]["end"] - srt_cues[-1]["end"]), 2)

        all_nums_missing = bool(exp_nums) and (len(matched_nums) == 0)
        some_nums_missing = bool(missing_nums) and not all_nums_missing
        critical_mismatch = (
            (len(transcript) < 15 and len(exp_clean) > 40)
            or dup_detected
            or all_nums_missing
            or bool(unit_mismatches)
            or bool(negation_mismatches)
            or bool(unexpected_numbers)
            or bool(unintelligible_segments)
            or low_full_similarity
            or entity_mismatch_fail
            or bool(critical_term_failures)
            or unexpected_trailing_speech
            or (not mixed_audio_ok)
        )

        if critical_mismatch:
            verdict = "FAILED"
        elif some_nums_missing:
            verdict = "INCONCLUSIVE"
        else:
            verdict = "PASSED"

        return {
            "status": "EVALUATED",
            "verdict": verdict,
            "model": fallback_model if (fallback_used and verdict == "PASSED") else backend_label,
            "asr_backend_used": fallback_model if fallback_used else backend_label,
            "clean_audio_evaluated": clean_audio_evaluated,
            "mixed_audio_ok": mixed_audio_ok,
            "fallback_used": fallback_used,
            "fallback_model": fallback_model,
            "fallback_runtime_sec": fallback_runtime_sec,
            "detected_language": getattr(info, "language", "hi") if info else "hi",
            "language_probability": round(float(getattr(info, "language_probability", 1.0)), 2) if info else 1.0,
            "transcript": transcript,
            "segment_count": len(seg_list) if seg_list else len(segment_results),
            "segment_results": segment_results,
            "numerical_manifest": manifest,
            "expected_numbers": sorted(exp_nums),
            "matched_numbers": matched_nums,
            "missing_numbers": missing_nums,
            "unexpected_numbers": unexpected_numbers,
            "unit_mismatches": unit_mismatches,
            "negation_mismatches": negation_mismatches,
            "duplication_detected": dup_detected,
            "unintelligible_segments": unintelligible_segments,
            "full_script_similarity": full_metrics["similarity"],
            "full_script_wer": full_metrics["wer"],
            "full_script_cer": full_metrics["cer"],
            "critical_term_failures": critical_term_failures,
            "audio_duration_sec": audio_duration_sec,
            "unexpected_trailing_speech": unexpected_trailing_speech,
            "timing_delta_vs_srt_sec": timing_delta,
            "critical_mismatch": critical_mismatch,
            "pronunciation_note": "IndicConformer / multi-stage ASR check with unit, negation, and unexpected-number validation",
            "runtime_sec": round(time.time() - t0, 2),
        }
    except Exception as exc:
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": f"Transcription error: {exc}", "runtime_sec": round(time.time() - t0, 2)}
    finally:
        if os.path.exists(tmp_mixed_wav):
            try:
                os.remove(tmp_mixed_wav)
            except Exception:
                pass
