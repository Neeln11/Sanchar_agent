# Stage 0 Final Foundation Audit

## 1. Git Branch & Commit SHA Reconciliation (Task 1)
Verified via `git rev-parse` and `git log -n 5 --oneline`:
- **Development branch (`v2.3-editorial-intelligence`):**
  - Executable V2.3.4.2 candidate commit: `1fee70754fcaebe1218c07a016bb1f666f337370`
  - V2.3.4.2 report-only commit: `7e576339d3d70b74f5d6ae183cb0083996ebd646`
  - Stage 0 test/polish/long-form commit: `28fb6935c0bf5a3919a842deafd9bfcc757c5eaa` -> `8e5365a1378987af25b2ec9cf0868afbbd2c1a7c` (final Stage 0 reports committed on top).
- **Production branch (`main`):**
  - Pre-bot local `main`: `cb02a948951f35585a2d8571a39cbc2de482af4f`
  - Remote `origin/main`: `494e646bb90247c784f06a46532d07cb226a2459` (contains bot commits `ebda134` and `494e646` `chore: durable per-slot state merge` from Dec 10, already merged into `v2.3-editorial-intelligence` at `f6ece3c`).
  - `main` remains **untouched**; zero production merges or deployments occurred.

## 2. Existing V2.3.4.2 Acceptance Evidence Verified
- **Regression Suites:** `run_v2342_acceptance_tests.py` (`7/7`), `run_v23_regression_tests.py` (`24/24`), `run_v234_acceptance_tests.py` (`17/17`), `run_negative_tests.py` (`16/16`), plus Stage 0 `run_stage0_foundation_tests.py` (`6/6`).
- **Dev Regression Benchmark (`DEV_REGRESSION_AUDIO_BENCHMARK.json`):** `19/20` positive (`95.0%`), `30/30` negative rejected (`0.0%` FA).
- **Frozen Independent Benchmark (`INDEPENDENT_AUDIO_BENCHMARK.json`):** `19/20` positive (`95.0%`, `unseen_pos_05_history_1969` `INCONCLUSIVE`), `30/30` negative rejected (`0.0%` FA).
- **Local Acceptance (`LOCAL_ACCEPTANCE_REPORT.md`):** Batch 1 `4/4 PASSED` (`96, 94, 93, 95`) and Batch 2 `4/4 PASSED` (`95, 96, 95, 95`).
- **Cloud Acceptance (`CLOUD_ACCEPTANCE_REPORT.md`, commit `1fee707`):** `4/4 PASSED` (`49215120244`, `49215127016`, `49215133546`, `49215140174`, all `95/100`, `priv=[]` zero private voice leakage).

## 3. Benchmark Metric Completeness Investigation (Task 2)
- **Why `narration_metrics` was `null` in benchmark JSONs:** `acoustic_validator.validate_rendered_audio()` (lines 639–641) computes `compute_narration_metrics()` on every run and returns **`full_script_similarity`**, **`full_script_wer`**, **`full_script_cer`**, and **`duplication_detected`** as top-level keys (plus per-segment `similarity`, `wer`, `cer` inside `segment_results`), rather than a nested `"narration_metrics"` key. The benchmark wrapper scripts queried `res.get("narration_metrics")` and `res.get("dup_detected")`, serializing `null` even though **all mandatory narration checks executed in the exact production `validate_rendered_audio()` path**.
- **RBI Case (`pos_04_market_rbi`):** Expected `"रेपो रेट"` transcribed by IndicConformer as `"बोरेटो"` (`SequenceMatcher` ratio `0.40`, right at the `< 0.40` entity-substitution cutoff) due to English loanword `"repo rate"` pronunciation ambiguity, while numerical claims (`6.5%`, `2%`) and all Hindi context matched cleanly.

## 4. Hindi-Only Policy & Visual Polish (Tasks 5 & 7)
- **Isolated Hindi-Only Policy (`hindi_only_policy.py`):** Validated strict Devanagari ratios across `narration`, `captions`, `title`, `description`, `thumbnail_text`, `labels`, `cta`, and `dialogue` with controlled exceptions (`ISRO`, `CO2`, `API`, etc.), verified by `run_stage0_foundation_tests.py` (`test_01`–`test_03`). Not yet wired into active production.
- **U+2011 Missing-Glyph Fix (`auto_news_engine.py`):** Added `normalize_render_text()` replacing U+2011 (`‑`), U+2010, U+2212, and zero-width characters with ASCII `-` before PIL/ASS/SRT rendering, verified with Hindi conjuncts (`क्ष, त्र, ज्ञ, श्र, प्र, क्र, स्त`), vowel marks, word-boundary fitting, and 1080x1920 safe-area bounds (`test_04`).

## 5. December 10 Replay Clarification (Task 9)
- **Defective Originals Rejected (4/4):** V2.3.4.2 rejected all 4 original Dec 10 artifacts (`DAILY_20261210_01`–`04`).
- **Distinction:** Re-rendering `DAILY_20261210_01_INTL_TOP5` and `DAILY_20261210_04_FREE_AI_TOOL` with `sanitize_tts_hindi()` achieved **acoustic `PASSED`**, while full video gate still intentionally blocked the un-regenerated old Dec 10 JSON scene specs (`Senator` vs `Secretary of State` and `Official docs check (HTTP 200`). Full end-to-end fresh generation is proven by the 8 local and 4 cloud strict dry-run passes.
