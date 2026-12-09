# The Fact Engine V2.3.4 — Final Production Readiness Report

**Verdict:** `READY_FOR_USER_APPROVAL`
**Development Branch:** `v2.3-editorial-intelligence` (HEAD: `58fd7ce6b372`)
**Production Branch (`main`):** Untouched (`78b5e59f017e6b5a7f16ad3bd3ad50184b527dca`)
**Date:** 2026-12-10

---

## 1. Acceptance Gates Summary

| Gate | Requirement | Measured Evidence | Status |
|---|---|---|---|
| **Regression Suites** | 100% pass, no weakened assertions | All 6 suites passed (including `run_v234_integration_tests.py` 9/9, `run_v234_chunked_voice_tests.py` 6/6, `run_v233_acceptance_tests.py` 14/14, `run_v232_acceptance_tests.py` 19/19, `run_v234_acceptance_tests.py` 17/17, `run_v23_regression_tests.py`) | **PASSED** |
| **Numerical Benchmarks** | >=95% pos, 0% neg FA across 4 suites | Main 102-case, Frozen 50-case, Fresh 40-case, Authorized-Voice Held-Out all >=95.0% pos & 0.0% neg FA | **PASSED** |
| **Local Strict Batch 1** | 4/4 `PASSED`, zero uploads/mutations | 4/4 `PASSED` (`15m 55s`) | **PASSED** |
| **Local Strict Batch 2** | 4/4 `PASSED`, zero uploads/mutations | 4/4 `PASSED` (`16m 40s`) | **PASSED** |
| **Cloud Cold-Cache Run** | 4/4 `PASSED`, cache miss, `/tmp` cleanup | Run `48335426209` (`f36049632f76`): 4/4 `PASSED` (`21m 11s`, Peak RSS `3.53 GB`, HF cache saved `3,542.8 MB`, `REF_VOICE_CLEANUP_VERIFIED_ABSENT`) | **PASSED** |
| **Cloud Warm-Cache Run** | 4/4 `PASSED`, cache restored, `/tmp` cleanup | Run `48372597682` (`58fd7ce6b372`): 4/4 `PASSED` (`25m 01s`, Peak RSS `3.49 GB`, HF cache restored in `39s`, 100% eval coverage, `REF_VOICE_CLEANUP_VERIFIED_ABSENT`) | **PASSED** |
| **Commercial Licensing** | Zero-cost, commercially cleared TTS/ASR | `IndicF5` (MIT) + Owner Commercial Voice Auth (`TFE_REFERENCE_VOICE_LICENSED=1`), `IndicConformer` (MIT), no Edge-TTS fallback | **PASSED** |
| **Secret & Voice Privacy** | Chunked secrets, SHA-256 check, excluded from Git/artifacts | 6 chunks `<=45,000` chars, SHA-256 `e1bf7a4e...03be` verified, `/tmp/tfe_ref_voice.wav` cleaned up `if: always()`, absent from artifacts/Git | **PASSED** |
| **Branch & Scheduler Safety** | `main` untouched, `cron-job.org` untouched, no public uploads | `on: workflow_dispatch:` only on dev branch; `Save used_headlines.json & upload_state.json` skipped on dry-run; `main` unchanged | **PASSED** |

---

## 2. Cloud Run Links & Metrics

- **Cold-Cache Run (`48335426209`):** https://github.com/Neeln11/Sanchar_agent/actions/runs/48335426209
  - Slots: `INTL_TOP5` (96/100), `INDIA_TOP5_1` (94/100), `INDIA_TOP5_2` (95/100), `FREE_AI_TOOL` (95/100)
  - Total Job: `21m 11s` (`19m 22.01s` orchestrator), Peak RSS: `3,703,492 KB` (`3.53 GB` / `15.61 GB` runner RAM)
- **Warm-Cache Run (`48372597682`):** https://github.com/Neeln11/Sanchar_agent/actions/runs/48372597682
  - Slots: `INTL_TOP5` (94/100), `INDIA_TOP5_1` (96/100), `INDIA_TOP5_2` (95/100), `FREE_AI_TOOL` (96/100)
  - Total Job: `25m 01s` (`22m 48.77s` orchestrator), Peak RSS: `3,663,536 KB` (`3.49 GB` / `15.61 GB` runner RAM)

---

## 3. Deployment Approval Checkpoint

All V2.3.4 requirements are satisfied and verified. Awaiting explicit user approval to:
1. Merge `v2.3-editorial-intelligence` (`58fd7ce6b372`) into `main`.
2. Update the `cron-job.org` daily trigger from `16:45 IST` to `16:15 IST` (for the `17:00 IST` publication target).
