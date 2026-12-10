# V2.3.4.1 Baseline Audit (Phase 0)

**Date:** 2026-12-10T00:35:00+05:30
**Workspace:** `D:\GTA 6`
**Development Branch:** `v2.3-editorial-intelligence` (`c1950a148db93ed17dfcdf0223ad961590eb06e1`)
**Production Branch (`main`):** `248025719e1021e274df4fac27091558070850bb` (untouched)

## 1. Commit Reconciliation
- `58fd7ce6b372`: Final V2.3.4 code revision that passed Warm-Cache Cloud Acceptance (`4/4` slots, Run `48372597682`).
- `c1950a148db93ed17dfcdf0223ad961590eb06e1`: Added final V2.3.4 cloud acceptance & readiness reports in `reports/v234_final_integration/` without altering runtime code.
- **V2.3.4 Fixes Verified Intact:** IndicF5 + owner reference voice (`TFE_REFERENCE_VOICE_LICENSED=1`), chunked secrets reconstruction (`reconstruct_reference_voice.py`), `IndicConformer` RNNT + CTC mixed-audio fallback (`acoustic_validator.py`), empty-manifest indefinite `"एक"` fix, and `llm_client.py` last-provider budget fix.

## 2. Hardcoded 17:00 IST Dependencies Found
1. `daily_orchestrator.py`: `resolve_publish_schedule(publish_time_ist="17:00")` and `run_cycle(..., publish_time_ist="17:00")` and CLI default `--publish-time-ist="17:00"`.
2. `.github/workflows/daily_fact_engine.yml`: `workflow_dispatch.inputs.publish_time_ist.default: "17:00"` and `python daily_orchestrator.py` full-batch execution.
3. `daily_orchestrator.py`: Processes all 4 categories (`INTL_TOP5`, `INDIA_TOP5_1`, `INDIA_TOP5_2`, `FREE_AI_TOOL`) in a single loop and publishes all 4 to the same `publishAt`.

## 3. Existing Persistence & Auth Audit
- **State Files:** `Viral_Clips/Metadata/used_headlines.json` and `Viral_Clips/Metadata/upload_state.json`, persisted via `persist_durable_state()` and committed back on non-dry-run GitHub Actions runs (`[16]`).
- **YouTube Credentials:** `youtube_uploader.py --check` returned `STATUS: READY_FOR_AUTO_UPLOAD`. `youtubeAnalytics` v2 (`yt-analytics.readonly`) + `youtube` v3 (`Data API`) are both authorized and working (`21` analytics rows, `engagedViews` supported).
- **Dry-Run vs Production:** Dry-run skips `upload_state` writes, skips YouTube upload/reconciliation, and skips GitHub state commit (`if: inputs.dry_run != true`).
