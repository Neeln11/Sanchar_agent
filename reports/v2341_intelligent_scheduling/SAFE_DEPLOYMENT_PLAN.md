# Safe Deployment & Rollback Plan (V2.3.4.1)

## Current Isolation
- **Development Branch:** `v2.3-editorial-intelligence`
- **Production Branch (`main`):** Untouched (`248025719e1021e274df4fac27091558070850bb`)
- **Live Scheduler (`cron-job.org`):** Untouched

## Deployment Steps (Only After Explicit Owner Approval)
1. Merge `v2.3-editorial-intelligence` into `main` (this also registers `.github/workflows/analytics_collector.yml` on the default branch).
2. Configure `cron-job.org` (or periodic dispatcher) for the 4 provisional experimental windows (`08:00`, `12:30`, `17:30`, `20:30` IST -> publishing at `08:30`, `13:00`, `18:00`, `21:00` IST) plus periodic `analytics_collector.yml` runs.
3. Monitor Days 1–7 baseline collection in `Viral_Clips/Metadata/performance_history.json` and `slot_execution_state.json`.

## Instant Rollback
- Emergency pause: set `"paused": true` in `publication_schedule.json`.
- Schedule rollback: `python -c "import schedule_manager as sm; sm.rollback_schedule()"`.
- Full-batch fallback: dispatch `daily_fact_engine.yml` with `execution_mode=full_batch`.
