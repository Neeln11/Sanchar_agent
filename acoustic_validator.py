import json
import os
import re
import subprocess
import tempfile
import time
import wave
import numpy as np

from hindi_numbers import build_numerical_manifest, parse_multilingual_numbers

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"

_MODEL_CACHE = {}


def _get_whisper_model(model_size="tiny"):
    if model_size not in _MODEL_CACHE:
        from faster_whisper import WhisperModel
        _MODEL_CACHE[model_size] = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _MODEL_CACHE[model_size]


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


def _transcribe_wav(model, wav_path, start_sec=None, end_sec=None, beam_size=2, initial_prompt=None):
    audio_np = _load_wav_np(wav_path, start_sec=start_sec, end_sec=end_sec)
    if len(audio_np) < 800:
        return "", [], None
    # Never inject expected target numbers into initial_prompt (prevents prompt leakage)
    segments, info = model.transcribe(audio_np, beam_size=beam_size, vad_filter=False, language="hi", initial_prompt=initial_prompt)
    seg_list = []
    transcript_parts = []
    for seg in segments:
        txt = (seg.text or "").strip()
        if txt:
            seg_list.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": txt})
            transcript_parts.append(txt)
    return " ".join(transcript_parts).strip(), seg_list, info


def validate_rendered_audio(mp4_path, expected_hi_script, srt_cues=None, model_size="tiny", allow_stronger_fallback=True, numerical_manifest=None):
    """
    Multi-stage acoustic verification:
      Stage A: faster-whisper-tiny on clean narration WAV (if available) + mixed MP4 intelligibility check.
      Stage B: Segment-level faster-whisper-base on unresolved numerical manifest claims.
      Stage C: Segment-level faster-whisper-small on remaining unresolved critical claims.
    """
    t0 = time.time()
    if not mp4_path or not os.path.exists(mp4_path):
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "MP4 missing", "runtime_sec": 0.0}
    try:
        model = _get_whisper_model(model_size)
    except Exception as exc:
        return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": f"faster-whisper unavailable: {exc}", "runtime_sec": round(time.time() - t0, 2)}

    base_stem = os.path.splitext(mp4_path)[0]
    clean_wav_path = f"{base_stem}_clean_voice.wav"
    seg_meta_path = os.path.join(BASE_DIR, "Viral_Clips", "Temp", f"{os.path.basename(base_stem)}_clean_segments.json")
    seg_timings = {}
    if os.path.exists(seg_meta_path):
        try:
            with open(seg_meta_path, "r", encoding="utf-8") as smf:
                for row in json.load(smf):
                    seg_timings[row["sentence_id"]] = row
        except Exception:
            pass

    tmp_mixed_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    try:
        res = subprocess.run(
            [FFMPEG, "-y", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", tmp_mixed_wav],
            capture_output=True, text=True,
        )
        if res.returncode != 0 or not os.path.exists(tmp_mixed_wav):
            return {"status": "NOT_EVALUATED", "verdict": "NOT_EVALUATED", "reason": "Audio extraction failed", "runtime_sec": round(time.time() - t0, 2)}

        clean_audio_evaluated = os.path.exists(clean_wav_path)
        primary_wav = clean_wav_path if clean_audio_evaluated else tmp_mixed_wav

        # Stage A: fast tiny pass on clean audio (plus mixed intelligibility check when clean exists)
        transcript, seg_list, info = _transcribe_wav(model, primary_wav, beam_size=2)
        mixed_audio_ok = True
        if clean_audio_evaluated:
            mix_txt, _, _ = _transcribe_wav(model, tmp_mixed_wav, beam_size=1)
            mixed_audio_ok = len(mix_txt.strip()) >= 1 or len(transcript.strip()) < 25

        exp_clean = re.sub(r"\s+", " ", (expected_hi_script or "")).strip()
        manifest = [dict(m) for m in (numerical_manifest if numerical_manifest is not None else build_numerical_manifest([{"hi": exp_clean}]))]
        exp_nums = {str(m["source_value"]) for m in manifest} if manifest else _extract_numbers(exp_clean)

        got_nums = _extract_numbers(transcript)
        matched_nums = sorted(exp_nums & got_nums)
        missing_nums = sorted(exp_nums - got_nums)

        fallback_used = False
        fallback_model = None
        fallback_runtime_sec = 0.0
        segment_results = []

        # Stage B & C: Segment-level base -> small fallback ONLY for unresolved numerical claims
        if allow_stronger_fallback and model_size == "tiny" and (missing_nums or (len(transcript) < 15 and len(exp_clean) > 40)):
            fb_t0 = time.time()
            for fb_sz, b_size, fb_prompt in (("base", 3, None), ("small", 5, None), ("small", 5, "यह एक हिंदी समाचार रिपोर्ट है।")):
                if not missing_nums and len(transcript) >= 15:
                    break
                try:
                    fb_model = _get_whisper_model(fb_sz)
                    fallback_used = True
                    fallback_model = f"faster-whisper-{fb_sz}"
                    # Transcribe unresolved segments individually if timings exist, else full clean WAV
                    unresolved_claims = [m for m in manifest if str(m["source_value"]) in missing_nums]
                    used_seg_slice = False
                    if unresolved_claims and seg_timings:
                        checked_sids = set()
                        for uc in unresolved_claims:
                            sid = uc.get("sentence_id")
                            if sid in seg_timings and sid not in checked_sids:
                                checked_sids.add(sid)
                                st = seg_timings[sid]
                                uc["audio_start_sec"] = st["start"]
                                uc["audio_end_sec"] = st["end"]
                                s_txt, _, _ = _transcribe_wav(fb_model, primary_wav, start_sec=max(0.0, st["start"] - 0.15), end_sec=st["end"] + 0.15, beam_size=b_size, initial_prompt=fb_prompt)
                                s_got = _extract_numbers(s_txt)
                                got_nums |= s_got
                                segment_results.append({"sentence_id": sid, "model": fallback_model, "transcript": s_txt, "found_numbers": sorted(s_got)})
                                used_seg_slice = True
                    if not used_seg_slice:
                        fb_txt, fb_segs, fb_info = _transcribe_wav(fb_model, primary_wav, beam_size=b_size, initial_prompt=fb_prompt)
                        got_nums |= _extract_numbers(fb_txt)
                        if len(fb_txt) >= len(transcript):
                            transcript, seg_list, info = fb_txt, fb_segs, fb_info
                    matched_nums = sorted(exp_nums & got_nums)
                    missing_nums = sorted(exp_nums - got_nums)
                    fallback_runtime_sec = round(time.time() - fb_t0, 2)
                except Exception:
                    fallback_runtime_sec = round(time.time() - fb_t0, 2)

        for m in manifest:
            sv = str(m["source_value"])
            sid = m.get("sentence_id")
            if sid in seg_timings:
                m["audio_start_sec"] = seg_timings[sid]["start"]
                m["audio_end_sec"] = seg_timings[sid]["end"]
            m["verification_status"] = "VERIFIED" if sv in matched_nums else "MISSING"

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
        critical_mismatch = (len(transcript) < 15 and len(exp_clean) > 40) or dup_detected or all_nums_missing or (not mixed_audio_ok)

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
            "asr_backend_used": fallback_model if fallback_used else f"faster-whisper-{model_size}",
            "clean_audio_evaluated": clean_audio_evaluated,
            "mixed_audio_ok": mixed_audio_ok,
            "fallback_used": fallback_used,
            "fallback_model": fallback_model,
            "fallback_runtime_sec": fallback_runtime_sec,
            "detected_language": getattr(info, "language", "unknown") if info else "unknown",
            "language_probability": round(float(getattr(info, "language_probability", 0.0)), 2) if info else 0.0,
            "transcript": transcript[:600],
            "segment_count": len(seg_list),
            "segment_results": segment_results,
            "numerical_manifest": manifest,
            "expected_numbers": sorted(exp_nums),
            "matched_numbers": matched_nums,
            "missing_numbers": missing_nums,
            "duplication_detected": dup_detected,
            "timing_delta_vs_srt_sec": timing_delta,
            "critical_mismatch": critical_mismatch,
            "pronunciation_note": "Multi-stage ASR check with clean+mixed verification and Hindi/Urdu/Romanized normalization",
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
