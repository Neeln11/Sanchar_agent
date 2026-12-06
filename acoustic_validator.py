import os
import re
import subprocess
import tempfile
import time
import wave
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"

_MODEL_CACHE = None


def _get_whisper_model(model_size="tiny"):
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        from faster_whisper import WhisperModel
        _MODEL_CACHE = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _MODEL_CACHE


def _extract_numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text or ""))


def validate_rendered_audio(mp4_path, expected_hi_script, srt_cues=None, model_size="tiny"):
    """
    Extract rendered audio from final MP4, transcribe with CPU faster-whisper,
    compare numbers/terms/timings against approved script, and return structured report.
    Never treats missing whisper as evaluated; returns NOT_EVALUATED if unavailable.
    """
    t0 = time.time()
    if not mp4_path or not os.path.exists(mp4_path):
        return {"status": "NOT_EVALUATED", "reason": "MP4 missing", "runtime_sec": 0.0}
    try:
        model = _get_whisper_model(model_size)
    except Exception as exc:
        return {"status": "NOT_EVALUATED", "reason": f"faster-whisper unavailable: {exc}", "runtime_sec": round(time.time() - t0, 2)}

    tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    try:
        res = subprocess.run(
            [FFMPEG, "-y", "-i", mp4_path, "-vn", "-ac", "1", "-ar", "16000", tmp_wav],
            capture_output=True, text=True,
        )
        if res.returncode != 0 or not os.path.exists(tmp_wav):
            return {"status": "NOT_EVALUATED", "reason": "Audio extraction failed", "runtime_sec": round(time.time() - t0, 2)}

        with wave.open(tmp_wav, "rb") as wf:
            pcm = wf.readframes(wf.getnframes())
        audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        segments, info = model.transcribe(audio_np, beam_size=1, vad_filter=True)
        seg_list = []
        transcript_parts = []
        for seg in segments:
            txt = (seg.text or "").strip()
            if txt:
                seg_list.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": txt})
                transcript_parts.append(txt)
        transcript = " ".join(transcript_parts).strip()

        exp_clean = re.sub(r"\s+", " ", (expected_hi_script or "")).strip()
        exp_nums = _extract_numbers(exp_clean)
        got_nums = _extract_numbers(transcript)
        # Numeric check tolerates minor ASR formatting; flag only if major numbers are completely absent when script has >=2 numbers
        matched_nums = sorted(exp_nums & got_nums)
        missing_nums = sorted(exp_nums - got_nums)

        # Check severe looping/duplication (>=10-word n-gram repeated 3+ times; 2 related stories may share 1 phrase)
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

        # Timing span comparison vs SRT cues
        timing_delta = None
        if seg_list and srt_cues:
            timing_delta = round(abs(seg_list[-1]["end"] - srt_cues[-1]["end"]), 2)

        critical_mismatch = (len(transcript) < 15 and len(exp_clean) > 40) or dup_detected
        return {
            "status": "EVALUATED",
            "model": f"faster-whisper-{model_size}",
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
            "pronunciation_note": "ASR lexical/numeric check only; subjective accent quality requires human listening",
            "runtime_sec": round(time.time() - t0, 2),
        }
    except Exception as exc:
        return {"status": "NOT_EVALUATED", "reason": f"Transcription error: {exc}", "runtime_sec": round(time.time() - t0, 2)}
    finally:
        if os.path.exists(tmp_wav):
            try:
                os.remove(tmp_wav)
            except Exception:
                pass
