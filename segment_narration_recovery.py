"""
Stage 0.1 Intelligent Segment-Level Hindi Narration Recovery & Assembly.
Single shared production-equivalent recovery engine used by auto_news_engine.py
and run_stage0_longform_benchmark.py.
"""

import hashlib
import json
import os
import re
import shutil
import time
import wave
import numpy as np

import acoustic_validator as av
import content_brain as cb
import hindi_numbers as hn
import indic_audio_models as iam


def split_hindi_sentences(text_or_segments):
    """Split text into natural complete Hindi sentence segments or clean an existing list."""
    if isinstance(text_or_segments, (list, tuple)):
        out = []
        for s in text_or_segments:
            st = str(s or "").strip()
            if st:
                out.append(st)
        return out
    raw = str(text_or_segments or "").strip()
    if not raw:
        return []
    parts = [p.strip() for p in re.split(r"(?<=[।!?])\s+", raw) if p.strip()]
    return parts if parts else [raw]


def segment_text_hash(text):
    norm = re.sub(r"\s+", " ", str(text or "").strip())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def analyze_wav_health(wav_path):
    with wave.open(wav_path, "rb") as w:
        sr = w.getframerate()
        arr = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    dur = len(arr) / float(sr)
    clipped = int(np.sum(np.abs(arr) >= 32700))
    rms = float(np.sqrt(np.mean(arr.astype(np.float64) ** 2))) if len(arr) else 0.0
    win = max(1, int(0.1 * sr))
    max_sil_run = 0.0
    cur_run = 0.0
    for i in range(0, max(0, len(arr) - win), win):
        w_rms = float(np.sqrt(np.mean(arr[i:i + win].astype(np.float64) ** 2)))
        if w_rms < 150.0:
            cur_run += 0.1
            max_sil_run = max(max_sil_run, cur_run)
        else:
            cur_run = 0.0
    return {
        "duration_sec": round(dur, 3),
        "clipped_samples": clipped,
        "rms": round(rms, 1),
        "max_silence_sec": round(max_sil_run, 2),
    }


def validate_semantic_equivalence(original_text, candidate_text):
    """Ensure repair restructuring preserves numbers, units, and negation polarity."""
    orig_pairs = {(p["value"], p["unit"]) for p in hn.extract_numbers_with_units(original_text)}
    cand_pairs = {(p["value"], p["unit"]) for p in hn.extract_numbers_with_units(candidate_text)}
    if orig_pairs != cand_pairs:
        return False, f"NUM_OR_UNIT_CHANGED:{sorted(orig_pairs)}->{sorted(cand_pairs)}"
    if hn.has_negation_cue(original_text) != hn.has_negation_cue(candidate_text):
        return False, "NEGATION_POLARITY_CHANGED"
    return True, "OK"


# Semantically equivalent Hindi lexical substitutions for pronunciation-hard words
_EQUIV_RESTRUCTURE_MAP = [
    (r"(?:^|(?<=\s))तुरंत(?=\s|[।,.!?]|$)", "फौरन"),
    (r"(?:^|(?<=\s))अत्यंत(?=\s|[।,.!?]|$)", "बहुत"),
    (r"(?:^|(?<=\s))अद्भुत(?=\s|[।,.!?]|$)", "गजब"),
    (r"(?:^|(?<=\s))विशाल(?=\s|[।,.!?]|$)", "बहुत बड़ा"),
    (r"(?:^|(?<=\s))पेड योजना(?=\s|[।,.!?]|$)", "भुगतान वाली योजना"),
    (r"(?:^|(?<=\s))जांच सकते(?=\s|[।,.!?]|$)", "परख सकते"),
]


def build_repair_candidate(base_text, attempt_idx):
    """
    Generate a justified deterministic repair configuration (text, seed, speed)
    for repair attempt 1 or 2 without dropping facts, names, numbers, or negation cues.
    """
    clean = cb.sanitize_tts_hindi(base_text)
    if attempt_idx == 1:
        # Attempt 1: Add gentle prosodic pauses around negation cues, proper names ("नाम X था"), and numbers
        repaired = re.sub(r"\s+(बिना|नहीं|मत)\s+", r", \1 ", clean)
        repaired = re.sub(r"(?:^|(?<=\s))नाम\s+([\u0900-\u097F]+)\s+(था|थी|है)(?=\s|[।,.!?]|$)", r"नाम, \1, \2", repaired)
        repaired = re.sub(r"\s+(रुपये|प्रतिशत|करोड़|लाख|हजार|मिलियन|बिलियन)(?=\s|[।,.!?]|$)", r", \1", repaired)
        repaired = re.sub(r",{2,}", ",", repaired)
        return repaired, 101, 0.98
    # Attempt 2: Semantically equivalent Hindi restructuring + slightly slower articulation + new seed
    repaired = clean
    for pat, rep in _EQUIV_RESTRUCTURE_MAP:
        repaired = re.sub(pat, rep, repaired)
    repaired = re.sub(r"\s+(बिना|नहीं|मत)\s+", r", \1, ", repaired)
    repaired = re.sub(r"(?:^|(?<=\s))नाम\s+([\u0900-\u097F]+)\s+(था|थी|है)(?=\s|[।,.!?]|$)", r"नाम, \1, \2", repaired)
    repaired = re.sub(r",{2,}", ",", repaired)
    ok_sem, _ = validate_semantic_equivalence(clean, repaired)
    if not ok_sem:
        repaired = clean
    return repaired, 202, 0.95


def validate_segment_audio(wav_path, expected_text):
    """Validate a single synthesized Hindi WAV segment with IndicConformer + audio health checks."""
    health = analyze_wav_health(wav_path)
    if health["duration_sec"] < 0.35 or health["rms"] < 80.0:
        return {
            "passed": False,
            "reason": "SILENT_OR_TOO_SHORT",
            "transcript": "",
            "health": health,
            "metrics": {"similarity": 0.0, "wer": 1.0, "cer": 1.0, "entity_role_mismatches": []},
        }
    if health["clipped_samples"] > 0:
        return {
            "passed": False,
            "reason": f"CLIPPING_DETECTED:{health['clipped_samples']}",
            "transcript": "",
            "health": health,
            "metrics": {"similarity": 0.0, "wer": 1.0, "cer": 1.0, "entity_role_mismatches": []},
        }
    if health["max_silence_sec"] > 1.8:
        return {
            "passed": False,
            "reason": f"EXCESSIVE_SILENCE:{health['max_silence_sec']}s",
            "transcript": "",
            "health": health,
            "metrics": {"similarity": 0.0, "wer": 1.0, "cer": 1.0, "entity_role_mismatches": []},
        }

    transcript = iam.transcribe_hindi_wav(wav_path, decoder="rnnt")
    crit_failures = av.check_critical_term_coverage(expected_text, transcript)
    if len(transcript.strip()) < 3 or crit_failures:
        ctc_txt = iam.transcribe_hindi_wav(wav_path, decoder="ctc")
        ctc_crit = av.check_critical_term_coverage(expected_text, ctc_txt) if ctc_txt.strip() else crit_failures
        if len(ctc_txt.strip()) > len(transcript.strip()) or (crit_failures and not ctc_crit):
            transcript = ctc_txt
            crit_failures = ctc_crit

    metrics = av.compute_narration_metrics(expected_text, transcript)
    reasons = []
    if len(expected_text.strip()) >= 12 and (len(transcript.strip()) < 3 or metrics["similarity"] < 0.68):
        reasons.append(f"LOW_SIMILARITY:{metrics['similarity']}")
    if metrics.get("max_corrupted_word_run", 0) >= 4:
        reasons.append(f"CORRUPTED_RUN:{metrics['max_corrupted_word_run']}")
    if metrics.get("entity_role_mismatches"):
        reasons.append(f"ENTITY_MISMATCH:{metrics['entity_role_mismatches']}")
    if crit_failures:
        reasons.extend(crit_failures)
    if hn.has_negation_cue(expected_text) != hn.has_negation_cue(transcript):
        reasons.append("NEGATION_MISMATCH")

    # Proper-name fidelity check (e.g., "नाम आरव था" vs "नाम आरोह था")
    m_name = re.search(r"(?:^|\s)नाम\s+([\u0900-\u097F]{2,})(?=\s|[।,.!?]|$)", expected_text)
    if m_name:
        exp_name = m_name.group(1)
        from difflib import SequenceMatcher
        best_name_sim = max((SequenceMatcher(None, exp_name, w).ratio() for w in transcript.split()), default=0.0)
        if best_name_sim < 0.72:
            reasons.append(f"NAME_MISMATCH:{exp_name}")

    exp_nums = {(p["value"], p["unit"]) for p in hn.extract_numbers_with_units(expected_text)}
    obs_nums = {(p["value"], p["unit"]) for p in hn.extract_numbers_with_units(transcript)}
    if exp_nums and not exp_nums.issubset(obs_nums):
        reasons.append(f"NUMBER_MISMATCH:exp={sorted(exp_nums)},obs={sorted(obs_nums)}")

    return {
        "passed": len(reasons) == 0,
        "reason": ";".join(reasons) if reasons else "OK",
        "transcript": transcript,
        "health": health,
        "metrics": metrics,
    }


def assemble_validated_segments(seg_wavs, out_full_wav, target_rms=3200.0):
    """Normalize segment RMS volume without clipping and concatenate in exact order."""
    sr = 24000
    chunks = []
    timings = []
    cur = 0.0
    for idx, wp in enumerate(seg_wavs):
        with wave.open(wp, "rb") as w:
            sr = w.getframerate()
            arr = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        rms = float(np.sqrt(np.mean(arr ** 2))) if len(arr) else 0.0
        if rms > 50.0:
            gain = min(2.2, max(0.5, target_rms / rms))
            arr = arr * gain
        peak = float(np.max(np.abs(arr))) if len(arr) else 0.0
        if peak > 29500.0:
            arr = arr * (29500.0 / peak)
        pcm = np.clip(arr, -32000.0, 32000.0).astype(np.int16)
        dur = len(pcm) / float(sr)
        chunks.append(pcm)
        timings.append({"sentence_id": idx, "start": round(cur, 3), "end": round(cur + dur, 3)})
        cur += dur
        if idx < len(seg_wavs) - 1:
            chunks.append(np.zeros(int(0.15 * sr), dtype=np.int16))
            cur += 0.15
    chunks.append(np.zeros(int(0.35 * sr), dtype=np.int16))
    full = np.concatenate(chunks) if chunks else np.zeros(int(0.5 * sr), dtype=np.int16)
    os.makedirs(os.path.dirname(os.path.abspath(out_full_wav)), exist_ok=True)
    with wave.open(out_full_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(full.tobytes())
    return timings


def synthesize_and_recover_segments(
    raw_segments,
    work_dir,
    out_full_wav,
    nfe_step=8,
    max_repairs_per_segment=2,
    max_episode_repairs=8,
    max_episode_runtime_sec=1800,
    require_commercial=True,
    validate_full_after_assembly=True,
):
    """
    Production-equivalent segment-level synthesis, independent validation,
    bounded targeted repair (max 2 extra attempts per failed segment), and final assembly.
    """
    t0 = time.time()
    os.makedirs(work_dir, exist_ok=True)
    segments = split_hindi_sentences(raw_segments)
    clean_texts = [cb.sanitize_tts_hindi(s) for s in segments]

    records = []
    seen_configs = {}  # sid -> set of (text, seed, speed)
    synth_sec = 0.0
    val_sec = 0.0
    repair_sec = 0.0

    # --- PASS 1: Initial synthesis of all segments ---
    ts0 = time.time()
    iam.get_indicf5_tts()
    for idx, txt in enumerate(clean_texts):
        seg_id = f"seg_{idx:02d}"
        sw = os.path.join(work_dir, f"{seg_id}_v0.wav")
        seed = 42 + idx
        iam.synthesize_hindi_wav(txt, sw, nfe_step=nfe_step, require_commercial=require_commercial, seed=seed)
        seen_configs[idx] = {(txt, seed, 1.0)}
        records.append({
            "segment_id": idx,
            "stable_id": seg_id,
            "expected_text": txt,
            "spoken_text": txt,
            "expected_hash": segment_text_hash(txt),
            "wav_path": sw,
            "attempts": 1,
            "repaired": False,
            "repair_history": [],
            "passed": False,
            "validation": None,
        })
    synth_sec += round(time.time() - ts0, 2)
    iam.unload_indicf5_tts()

    # --- PASS 2: Independent validation of every segment ---
    tv0 = time.time()
    iam.get_indic_conformer_asr()
    failed_indices = []
    for rec in records:
        vres = validate_segment_audio(rec["wav_path"], rec["expected_text"])
        rec["validation"] = vres
        rec["passed"] = vres["passed"]
        if not vres["passed"]:
            failed_indices.append(rec["segment_id"])
    val_sec += round(time.time() - tv0, 2)
    first_attempt_passed = (len(failed_indices) == 0)
    initial_failed_count = len(failed_indices)

    # --- PASS 3: Bounded targeted repair ONLY on failed segments ---
    total_repairs_used = 0
    for r_round in range(1, max_repairs_per_segment + 1):
        if not failed_indices:
            break
        if total_repairs_used >= max_episode_repairs or (time.time() - t0) >= max_episode_runtime_sec:
            break

        tr0 = time.time()
        iam.unload_indic_conformer_asr()
        iam.get_indicf5_tts()
        repaired_this_round = []
        for sid in failed_indices:
            if total_repairs_used >= max_episode_repairs or (time.time() - t0) >= max_episode_runtime_sec:
                break
            rec = records[sid]
            cand_txt, seed, speed = build_repair_candidate(rec["expected_text"], r_round)
            cfg = (cand_txt, seed, speed)
            if cfg in seen_configs[sid]:
                continue
            ok_sem, sem_reason = validate_semantic_equivalence(rec["expected_text"], cand_txt)
            if not ok_sem:
                rec["repair_history"].append({"round": r_round, "skipped": sem_reason})
                continue
            seen_configs[sid].add(cfg)
            sw_new = os.path.join(work_dir, f"{rec['stable_id']}_r{r_round}.wav")
            iam.synthesize_hindi_wav(cand_txt, sw_new, nfe_step=nfe_step, speed=speed, require_commercial=require_commercial, seed=seed)
            rec["spoken_text"] = cand_txt
            rec["wav_path"] = sw_new
            rec["attempts"] += 1
            total_repairs_used += 1
            repaired_this_round.append(sid)
        iam.unload_indicf5_tts()

        # Re-validate ONLY the repaired segments
        iam.get_indic_conformer_asr()
        still_failed = []
        for sid in failed_indices:
            rec = records[sid]
            if sid not in repaired_this_round:
                still_failed.append(sid)
                continue
            vres = validate_segment_audio(rec["wav_path"], rec["expected_text"])
            rec["repair_history"].append({
                "round": r_round,
                "spoken_text": rec["spoken_text"],
                "seed": seed,
                "speed": speed,
                "verdict": "PASSED" if vres["passed"] else "FAILED",
                "reason": vres["reason"],
            })
            rec["validation"] = vres
            rec["passed"] = vres["passed"]
            if vres["passed"]:
                rec["repaired"] = True
            else:
                still_failed.append(sid)
        repair_sec += round(time.time() - tr0, 2)
        failed_indices = still_failed

    iam.unload_indic_conformer_asr()

    # Fail closed if any mandatory segment remains invalid
    if failed_indices:
        return {
            "passed": False,
            "reason": f"SEGMENT_RECOVERY_EXHAUSTED:{failed_indices}",
            "first_attempt_passed": first_attempt_passed,
            "initial_failed_segments": initial_failed_count,
            "repaired_segments": sum(1 for r in records if r["repaired"]),
            "remaining_failed_segments": len(failed_indices),
            "retry_count": total_repairs_used,
            "synthesis_sec": round(synth_sec, 2),
            "validation_sec": round(val_sec, 2),
            "repair_sec": round(repair_sec, 2),
            "total_sec": round(time.time() - t0, 2),
            "segments": records,
            "full_validation": None,
        }

    # --- PASS 4: Assemble ONLY validated segments & run full-script validation ---
    seg_wavs = [r["wav_path"] for r in records]
    timings = assemble_validated_segments(seg_wavs, out_full_wav)
    for idx, tt in enumerate(timings):
        tt["tts_hi"] = records[idx]["spoken_text"]
        tt["expected_text"] = records[idx]["expected_text"]
    base_stem = os.path.splitext(out_full_wav)[0]
    shutil.copy2(out_full_wav, f"{base_stem}_clean_voice.wav")
    with open(f"{base_stem}_clean_segments.json", "w", encoding="utf-8") as f:
        json.dump(timings, f, ensure_ascii=False, indent=2)

    full_val = None
    final_passed = True
    if validate_full_after_assembly:
        tv_full0 = time.time()
        full_val = av.validate_rendered_audio(out_full_wav, " ".join(clean_texts), numerical_manifest=[])
        val_sec += round(time.time() - tv_full0, 2)
        final_passed = (full_val.get("verdict") == "PASSED")

    return {
        "passed": final_passed,
        "reason": "OK" if final_passed else f"FULL_ASSEMBLY_VALIDATION_FAILED:{full_val.get('verdict') if full_val else 'NONE'}",
        "first_attempt_passed": first_attempt_passed,
        "initial_failed_segments": initial_failed_count,
        "repaired_segments": sum(1 for r in records if r["repaired"]),
        "remaining_failed_segments": 0,
        "retry_count": total_repairs_used,
        "synthesis_sec": round(synth_sec, 2),
        "validation_sec": round(val_sec, 2),
        "repair_sec": round(repair_sec, 2),
        "total_sec": round(time.time() - t0, 2),
        "segments": records,
        "timings": timings,
        "full_validation": full_val,
    }
