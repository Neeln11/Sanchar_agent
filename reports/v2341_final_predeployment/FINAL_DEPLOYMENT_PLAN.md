# Final Deployment Plan (V2.3.4.1)

1. **Production Pause:** Temporarily disable the existing `16:45 IST` `cron-job.org` job before merging so old and new schedulers can never both publish.
2. **Merge to `main`:** Merge `v2.3-editorial-intelligence` into `main` (registers `.github/workflows/analytics_collector.yml` on the default branch).
3. **Validate Analytics Workflow on `main`:** Run `analytics_collector.yml` (`dry_run=true`) and verify `status=OK` before enabling live uploads.
4. **Enable Provisional Multi-Slot Triggers:** Configure `cron-job.org` for `08:00`, `12:30`, `17:30`, `20:30` IST (or larger lead time if cold-cache runtime warrants it) passing `execution_mode=single_slot`, `slot_id=...`, `dry_run=false`, `strict_eval=true`.
5. **Enable Periodic Analytics Collector:** Schedule `analytics_collector.yml` (`dry_run=false`) at `1h/6h/24h` intervals.
6. **Monitor First Live Batch:** Verify all 4 slots upload with distinct `publishAt` UTC timestamps and zero duplicate topics.
7. **Emergency Pause / Rollback:** Set `"paused": true` in `publication_schedule.json` or run `schedule_manager.rollback_schedule()`. Never roll back to pre-V2.3.4 Edge-TTS code.
