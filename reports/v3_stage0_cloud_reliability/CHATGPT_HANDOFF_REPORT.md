# Stage 0.1 — Cloud Narration Reliability Handoff Report

**Verdict:** `STAGE_0_CLOUD_RELIABILITY_PASSED_AWAITING_OWNER_REVIEW`  
**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `56c2e69327fdee5384ab889bc84430c78e348fc1`  
**Production `main`:** `494e646bb90247c784f06a46532d07cb226a2459` (untouched)

## 1. Executive Summary
Bounded segment-level narration synthesis, independent segment validation, targeted repair of failed segments only (max 2 extra attempts per segment), and RMS-consistent final assembly were implemented in `segment_narration_recovery.py` and wired into `auto_news_engine.py` and `run_stage0_longform_benchmark.py`.

All **6/6** cloud CPU benchmark compositions passed on standard `ubuntu-latest` (4 vCPU) runners, including cold-cache, warm-cache, and two previously unseen fresh Hindi scripts (`unseen_60s`, `unseen_180s`).

## 2. Cloud Benchmark Results (`ubuntu-latest`, 4 vCPU, `nfe_step=8`)

| Batch | GitHub Actions Run | Case | Segments | Audio Duration | Initial Failed | Repaired | Retries | Total Time | Peak RAM | Similarity | WER | CER | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cold-cache (`s01cold1`) | [49231357120](https://github.com/Neeln11/Sanchar_agent/actions/runs/49231357120) | `sci_60s` | 9 | 66.31s | 1 | 1 | 1 | 625.97s | 4030.9 MB | 0.988 | 0.022 | 0.008 | **PASSED** |
| Cold-cache (`s01cold1`) | [49231357120](https://github.com/Neeln11/Sanchar_agent/actions/runs/49231357120) | `moral_180s` | 23 | 157.42s | 3 | 3 | 3 | 1449.47s | 5606.0 MB | 0.970 | 0.037 | 0.017 | **PASSED** |
| Warm-cache | [49249800413](https://github.com/Neeln11/Sanchar_agent/actions/runs/49249800413) | `facts_60s` | 9 | 67.46s | 1 | 1 | 2 | 502.15s | 3862.2 MB | 0.987 | 0.022 | 0.003 | **PASSED** |
| Warm-cache | [49249800413](https://github.com/Neeln11/Sanchar_agent/actions/runs/49249800413) | `adv_180s` | 22 | 160.92s | 0 | 0 | 0 | 915.57s | 5584.1 MB | 0.981 | 0.030 | 0.008 | **PASSED** |
| Fresh Unseen | [49254378029](https://github.com/Neeln11/Sanchar_agent/actions/runs/49254378029) | `unseen_60s` | 8 | 62.63s | 0 | 0 | 0 | 600.46s | 3956.0 MB | 0.987 | 0.021 | 0.004 | **PASSED** |
| Fresh Unseen | [49254378029](https://github.com/Neeln11/Sanchar_agent/actions/runs/49254378029) | `unseen_180s` | 20 | 145.50s | 0 | 0 | 0 | 1356.20s | 5329.7 MB | 0.969 | 0.040 | 0.016 | **PASSED** |

- **Duplication / Missing / Unexpected Numbers / Negation Mismatches:** `0` across all 6 cases.
- **Peak RAM:** `5606.0 MB` max across all 6 runs (well within standard `ubuntu-latest` runner limits).
- **Private Voice Cleanup:** Verified `REF_VOICE_CLEANUP_VERIFIED_ABSENT` on all 3 cloud runs.

## 3. Known Failure Replay & Automated Tests
- **Cases A, B, C Replay:** `3/3 PASSED` on local CPU (`Case B` automatically caught initial synthesis issue on `नाम आरव था` and repaired it on Attempt 1 with prosodic pauses, achieving `similarity=1.0`, `wer=0.0`, `cer=0.0`). See `KNOWN_FAILURE_REPLAY.md`.
- **Automated Tests:** `19/19 PASSED` (`5/5` Stage 0.1 + `7/7` Stage 0 + `7/7` V2.3.4.2). See `REGRESSION_AND_PRIVACY_REPORT.md`.

## 4. Safety & Constraints Confirmation
- `main` untouched (`494e646bb90247c784f06a46532d07cb226a2459`).
- Zero public uploads, zero scheduler changes, zero paid APIs/billing, zero quality-gate weakening, zero private audio in Git.
- `OWNER_VIDEO_AND_AUDIO_REVIEW.html` and Stage 0 `private_audio/*.wav` preserved for owner review.
