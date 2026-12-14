# Stage 0.1 — Bounded Segment-Level Narration Recovery Implementation

**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `56c2e69327fdee5384ab889bc84430c78e348fc1`  
**Production `main`:** `494e646bb90247c784f06a46532d07cb226a2459` (untouched)

## 1. Existing Recovery Inspection & Reuse
- Inspected `indic_audio_models.py`, `acoustic_validator.py`, `auto_news_engine.py`, `daily_orchestrator.py`, `quality_gate.py`, and `run_stage0_longform_benchmark.py`.
- Reused `content_builder.sanitize_tts_hindi()`, `indic_audio_models.synthesize_hindi_wav()`, `indic_audio_models.transcribe_hindi_wav()`, and `acoustic_validator.validate_rendered_audio()` instead of duplicating TTS/ASR loaders or validation thresholds.
- Added an optional `seed=None` parameter to `indic_audio_models.synthesize_hindi_wav()` (`torch.manual_seed(int(seed))`) so bounded retry attempts use justified deterministic seed shifts alongside prosodic/lexical adjustments.

## 2. Unified Segment Recovery Module (`segment_narration_recovery.py`)
`synthesize_and_recover_segments()` implements the production-equivalent segment recovery pipeline:

1. **Sentence Splitting & Stable IDs:** `split_hindi_sentences()` splits narration into complete Hindi sentences (`seg_00`, `seg_01`, ...) with `segment_text_hash()` SHA-256 tracking.
2. **Pass 1 — Initial Synthesis:** Loads `IndicF5` once (`get_indicf5_tts()`) and synthesizes each segment (`seed = 42 + idx`, `nfe_step = 8`).
3. **Pass 2 — Independent Segment Validation:** Loads `IndicConformer` once (`get_indic_conformer_asr()`), unloads TTS/GC if needed, and validates every segment independently via `validate_segment_audio()`:
   - Audio health checks via `analyze_wav_health()` (`duration_sec >= 0.35`, `rms >= 80.0`, `clipped_samples == 0`, `max_silence_sec <= 1.8`).
   - Full Hindi narration checks (`check_narration_quality()`): similarity, WER, CER, word overlap, negation polarity cues, corrupted-word runs, and duplication.
   - Proper-name entity-role check on `"नाम <NAME> था/थी/है"` patterns so mispronounced names (e.g. `आरव` -> `आरोह`) are rejected even if overall sentence similarity is high.
4. **Pass 3 — Bounded Targeted Repair (Only Failed Segments):**
   - Already-accepted segments are preserved untouched and never regenerated.
   - Only failed segments enter repair (`max_repairs_per_segment=2`, `max_episode_repairs=8`, `max_episode_runtime_sec=1800`).
   - `build_repair_candidate()` applies justified deterministic changes (never repeating identical `(text, seed, speed)` configs):
     - **Attempt 1 (`seed=101`, `speed=0.98`):** Inserts natural prosodic pauses around negation cues (`बिना`, `नहीं`, `मत`), `"नाम <NAME> था/थी/है"`, and financial/scale units.
     - **Attempt 2 (`seed=202`, `speed=0.95`):** Applies semantically equivalent Hindi restructuring (`_EQUIV_RESTRUCTURE_MAP`, e.g., `तुरंत` -> `फौरन`, `अत्यंत` -> `बहुत`, `अद्भुत` -> `गजब`, `विशाल` -> `बहुत बड़ा`) plus prosodic pauses, gated by `validate_semantic_equivalence()` (requiring identical numbers, `"नाम <NAME>"` entities, and negation polarity).
   - Fail-closed: if any mandatory segment remains invalid after budget exhaustion, `synthesize_and_recover_segments()` returns `passed=False` and blocks episode assembly.
5. **Pass 4 — Final Assembly & Full-Script Validation:**
   - `assemble_validated_segments()` joins only validated segments with gentle RMS normalization (`target_rms=3200.0`, peak-limited to prevent clipping) and natural `0.20s` inter-sentence silence.
   - Re-runs `acoustic_validator.validate_rendered_audio()` on the assembled full WAV.
   - Wired into `auto_news_engine.generate_hindi_voice_and_english_subs()` when `TFE_TTS_PROVIDER=indicf5` and `TFE_SEGMENT_RECOVERY=1`, followed by existing mixed-audio BGM validation before final video acceptance.
