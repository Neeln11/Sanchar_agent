# Audio Benchmark Summary (V2.3.4.2)

## 1. Methodology & TTS Hash Caching
Synthesized audio segments in both benchmarks are cached by SHA-256 hash of `(script_text, ref_voice_sha256, provider, model_revision, nfe_step)` under `.cache/tts_bench/` (gitignored), so validator re-runs do not regenerate unchanged TTS audio.

## 2. 50-Case Dev / Regression Audio Benchmark (`DEV_REGRESSION_AUDIO_BENCHMARK.json`)
Evaluated on `run_v2342_independent_benchmark.py` (20 positive + 30 negative real-audio cases):
- **Positive Acceptance:** `19/20` (**95.0%**; `pos_03_ai_tool` failed)
- **Negative Rejection:** `30/30` (**100.0%**)
- **Negative False Acceptance:** `0/30` (**0.0%**)

## 3. 50-Case Genuinely Unseen Independent Benchmark (`INDEPENDENT_AUDIO_BENCHMARK.json`)
Evaluated with the **frozen** `acoustic_validator.py` implementation on `run_v2342_unseen_benchmark.py` (20 unseen positive + 30 unseen negative real-audio cases):
- **Positive Acceptance:** `19/20` (**95.0%**; `unseen_pos_05_history_1969` marked `INCONCLUSIVE`, 19/20 `PASSED`)
- **Negative Rejection:** `30/30` (**100.0%** across number/decimal/year/unit/scale/negation mismatches, entity/role swaps, corrupted/silent/noise segments, trailing speech, repeated phrases, and truncated openings/endings)
- **Negative False Acceptance:** `0/30` (**0.0%**)
- **Acceptance Criteria (`>=95%` positive, `0%` negative FA):** **MET (`True`)**
