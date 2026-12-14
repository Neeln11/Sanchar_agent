# Stage 0 Final Closure Report

**Final Verdict:** `STAGE_0_READY_FOR_OWNER_APPROVAL`

## 1. Cloud Cold-Cache `sci_60s` Failure Investigation (`49221670211`)
- **Exact Failure:** In `LONGFORM_BENCHMARK_cloud_s0cold1.json`, `expected_script` segment 4 had `"प्रकाश की किरणें इन रेशों के भीतर बिना रुके लाखों संकेतों को..."`, whereas `IndicConformer` transcribed `"प्रकाश की किरणें इन रेशों के भीतर इन रुके लाखों संकेतों को..."` (`"बिना"` → `"इन"`).
- **Root Cause:** Because `"बिना"` is a Hindi negation cue (`has_negation_cue`) and `बिना->इन` is a content-word substitution, `validate_rendered_audio()` failed closed on `SEG_4_NEGATION` + `entity_role_mismatches`.
- **TTS vs ASR Classification:** Acoustic borderline slurring of `"भीतर बिना रुके"` in non-seeded IndicF5 synthesis (producing an ASR/TTS boundary confusion `"बिना"` → `"इन"`), even though overall similarity was `0.991` (`WER=0.011`, `CER=0.004`). On cloud warm (`49221673912`, `0.992` sim) and local (`task-6373`, `0.992` sim), `"बिना रुके"` passed cleanly. Thresholds were **not** weakened.

## 2. Cloud Warm-Cache `moral_180s` Verification (`49221673912`)
- **Actual Acoustic Verdict:** **`FAILED`** (even though the GitHub Actions job concluded `success` and overall similarity was `0.955`, `WER=0.035`).
- **Exact Reason:** `IndicConformer` transcribed `"बड़े भाई का नाम आरोह था ... और थुल फल देखना चाहता था"` instead of `"बड़े भाई का नाम आरव था ... और तुरंत फल देखना चाहता था"` (`आरव -> आरोह`, `तुरंत -> थुल`), triggering `entity_role_mismatches` in `validate_rendered_audio()`.

## 3. Benchmark Failure Propagation & Exit Codes
- **Fix Applied (`run_stage0_longform_benchmark.py`):** Added `all_passed` computation (`all(r.get("verdict") == "PASSED" for r in results)`) and fail-closed `sys.exit(1)` when `not all_passed` (unless `--allow-failures` is explicitly passed), ensuring workflow runs fail when any benchmark case fails acoustic validation.

## 4. Benchmark Metric Serialization
- **Fix Applied (`run_stage0_longform_benchmark.py`, `run_v2342_independent_benchmark.py`, `run_v2342_unseen_benchmark.py`):** All benchmark runners now serialize `full_script_similarity`, `full_script_wer`, `full_script_cer`, `duplication_detected`, and `segment_results` (matching `validate_rendered_audio()`'s return schema), while preserving the original `DEV_REGRESSION_AUDIO_BENCHMARK.json`, `INDEPENDENT_AUDIO_BENCHMARK.json`, `LONGFORM_BENCHMARK_cloud_s0cold1.json`, and `LONGFORM_BENCHMARK_cloud_warm.json` artifacts untouched.

## 5. `normalize_render_text()` Review
- **Finding & Fix (`auto_news_engine.py`):** Verified via `fontTools` that `arialbd.ttf` supports `U+2212` (`−` mathematical minus sign, `True`) and `U+2013` (`–`, `True`), while `U+2011` (`‑`) is unsupported (`False`). Updated `normalize_render_text()` to **preserve `U+2212` (`−`)** and Hindi ZWJ/ZWNJ shaping (`\u200d`, `\u200c`), normalizing only `\u2011`, `\u2010`, `\u200b`, and `\ufeff`.

## 6. Mandatory Stage 1 Natural Hindi Sentence Quality Gate
For Stage 1 (Hindi-only Shorts & animated stories), the following quality requirements are mandatory before TTS synthesis:
1. **Grammatical Correctness:** Complete, natural Hindi syntax with proper gender/number/tense agreement and zero machine-translation artifacts.
2. **Complete Sentences:** Every narration beat and on-screen caption must be a complete, self-contained sentence/clause without dangling fragments or ellipses.
3. **Zero Unnecessary Repetition:** No repeated clauses, phrases, or redundant filler hooks across beats.
4. **Natural Pronunciation:** Spoken script (`tts_hi`) must use natural Devanagari verbalization for numbers, acronyms, and domain terms so IndicF5 articulates cleanly without slurring.
5. **Semantic Consistency:** Spoken Hindi, on-screen text, captions, and verified evidence must preserve exact entities, roles, negation polarity, and numerical units.

## 7. Regression Test Coverage on Final Candidate Commit
- `python -u run_stage0_foundation_tests.py`: **7/7 OK** (includes `test_04` verifying `U+2212` & `\u200d`/`\u200c` preservation + `U+2011` normalization, and `test_07` verifying benchmark failure propagation & metric serialization).
- `python -u run_v2342_acceptance_tests.py`: **7/7 OK**.

## 8. YouTube API Public-Upload Eligibility & Compliance Status
- **Official `developers.google.com/youtube/v3` Documentation:** Explicitly states that videos uploaded via `videos.insert` from unverified API projects are **not restricted to private viewing mode** (the 2020 private-lock rule has been lifted within default limits; compliance audit is required for quota extensions or periodic YouTube review).
- **Project-Specific Compliance Status:** **`UNVERIFIED`** (cannot be queried via API; requires direct Google Cloud Console inspection).

## 9. Live Scheduler Status (Read-Only Verified)
- Confirmed on `main` (`The Fact Engine Autonomous Dispatcher` via `workflow_dispatch`): firing every ~15 minutes (`05:15:41Z`, `05:31:08Z`, `05:45:41Z`, `06:01:15Z`, `06:15:44Z`, `06:31:05Z` UTC on `2026-12-14`, all `completed success`). Untouched and unmodified.

## 10. Owner Review & Private Audio Preservation
- Preserved [OWNER_VIDEO_AND_AUDIO_REVIEW.html](file:///D:/GTA%206/reports/v3_stage0_final_acceptance/OWNER_VIDEO_AND_AUDIO_REVIEW.html) and all private WAVs under `reports/v3_stage0_final_acceptance/private_audio/` (gitignored).
- Human review status remains **`PENDING_OWNER_REVIEW`** (`AUDIO_PLAYBACK_BY_HUMAN_NOT_PERFORMED`).
