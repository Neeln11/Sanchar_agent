# Scheduler Activation Report (Phases 6 & 7)

- **Production Schedule on `main` (`e5687e1`):** [publication_schedule.json](file:///d:/GTA%206/publication_schedule.json) (`schedule_version: v2.3.4.1-exp-1`, `Asia/Kolkata`, `min_spacing_minutes: 180`, `grace_period_minutes: 20`, `generation_lead_time_minutes: 30`).
- **Provisional Experimental Windows:**
  - `INTL_TOP5` (WORLD NEWS): `08:00 IST` trigger -> `08:30 IST` publish
  - `INDIA_TOP5_1` (INDIA NEWS): `12:30 IST` trigger -> `13:00 IST` publish
  - `INDIA_TOP5_2` (BIZ & TECH): `17:30 IST` trigger -> `18:00 IST` publish
  - `FREE_AI_TOOL` (FREE AI TOOLS): `20:30 IST` trigger -> `21:00 IST` publish

## External `cron-job.org` Action Required From Owner
Because `cron-job.org` is an owner-authenticated external service, external scheduler jobs were **NOT modified** automatically. To activate live multi-slot production:
1. **Disable** the existing `16:45 IST` `cron-job.org` trigger.
2. **Option A (Recommended — Single Autonomous Adaptive Dispatcher):** Schedule `cron-job.org` every 15 minutes to `POST https://api.github.com/repos/Neeln11/Sanchar_agent/actions/workflows/periodic_dispatcher.yml/dispatches` with `{"ref":"main","inputs":{"dry_run":false,"live_slots":true}}`.
3. **Option B (Temporary Fixed Provisional Triggers):** Configure 4 `cron-job.org` jobs at `08:00`, `12:30`, `17:30`, `20:30` IST calling `daily_fact_engine.yml` with `execution_mode=single_slot`, `dry_run=false`, `strict_eval=true`.
4. **Analytics Collector:** Schedule `cron-job.org` (e.g. every 2 hours or at `09:30`, `14:00`, `19:00`, `22:00`, `03:00` IST) calling `analytics_collector.yml` with `{"ref":"main","inputs":{"dry_run":false}}`.
