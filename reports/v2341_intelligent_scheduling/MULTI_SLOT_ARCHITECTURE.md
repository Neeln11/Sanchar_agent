# Multi-Slot Publication Architecture (Phases 2 & 3)

## Overview
- **Config File:** [publication_schedule.json](file:///d:/GTA%206/publication_schedule.json) (`schedule_version: v2.3.4.1-exp-1`, `timezone: Asia/Kolkata`)
- **Manager:** [schedule_manager.py](file:///d:/GTA%206/schedule_manager.py)
- **Orchestrator:** [daily_orchestrator.py](file:///d:/GTA%206/daily_orchestrator.py) supports both `--execution-mode single_slot --slot-id <ID>` and `--execution-mode full_batch` (backward-compatible default).
- **Workflow:** [.github/workflows/daily_fact_engine.yml](file:///d:/GTA%206/.github/workflows/daily_fact_engine.yml) accepts `execution_mode`, `slot_id`, `publish_time_ist`, `dry_run`, `strict_eval`, `schedule_version`, `target_date`.

## Slot Isolation & Freshness
- Each `single_slot` run discovers fresh stories **only for its target category**, cross-checking `used_headlines.json` and same-day `content_history.json` entries to prevent duplicate topics across slots.
- Every slot resolves its `Asia/Kolkata` target time to canonical UTC `publishAt` (`ist_hhmm_to_utc_iso`), enforces `min_spacing_minutes: 180`, and applies `grace_period_minutes: 20`.
