# Production-Branch Dry-Run Report (`main` @ `e5687e1`)

All three workflows on `main` passed safe dry-run validation with zero public uploads and zero state mutations:

| Workflow | Run ID & URL | Conclusion | Duration | Key Result |
|---|---|---|---:|---|
| `daily_fact_engine.yml` (`single_slot` `INTL_TOP5`) | [48449458122](https://github.com/Neeln11/Sanchar_agent/actions/runs/48449458122) | `success` | `7m 43s` (`5m 42.76s` orch) | **96/100**, `2026-12-10T03:00:00Z`, `3.45 GB` RSS, `REF_VOICE_CLEANUP_VERIFIED_ABSENT` |
| `analytics_collector.yml` (`dry_run=true`) | [48449464216](https://github.com/Neeln11/Sanchar_agent/actions/runs/48449464216) | `success` | `19s` | `videos_inspected=34`, private cache verified |
| `periodic_dispatcher.yml` (`dry_run=true`) | [48449470343](https://github.com/Neeln11/Sanchar_agent/actions/runs/48449470343) | `success` | `5s` | `schedule_version="v2.3.4.1-exp-1"`, `due_count=0` at `07:04 IST` |
