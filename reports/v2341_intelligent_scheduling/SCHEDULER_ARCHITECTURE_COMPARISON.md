# Scheduler Architecture Comparison (Phase 9)

## Options Evaluated (Zero-Cost)
| Criterion | A: 4 Fixed cron-job.org Triggers | B: Periodic Dispatcher (`schedule_manager.check_due_slots`) | C: GitHub Actions `schedule:` Cron Only |
|---|---|---|---|
| **Scheduling Accuracy** | High (±1m) | High (±5m with 15m poll) | Poor (GitHub cron delays 15–45m+ at peak UTC hours) |
| **Dynamic Schedule Support** | Requires manual cron-job.org edits every week | **Full** (reads `publication_schedule.json` dynamically) | Requires YAML commits |
| **GH Actions Consumption** | 0 dispatcher overhead; 4 slot runs/day | ~96 tiny 5s checks/day if GH-hosted (~24 min/mo) or $0 if external | Unreliable timing |
| **Duplicate Risk** | Low if idempotent | Low (backed by `slot_execution_state.json` + concurrency) | Low |
| **Maintenance** | Manual edits for adaptive shifts | Zero manual edits once approved | Medium |

## Recommended Architecture
**Hybrid B + A:** Keep 4 `cron-job.org` triggers for the initial 30-day baseline/exploration windows (`08:00`, `12:30`, `17:30`, `20:30` IST) OR run a lightweight periodic dispatcher (`check_due_slots` in `schedule_manager.py`) once adaptive scheduling begins on Day 31+. Both enforce `publication_schedule.json` (`min_spacing_minutes=180`, `grace_period_minutes=20`, `paused` emergency stop, and `rollback_schedule()`).

> [!NOTE]
> Live `cron-job.org` settings were **NOT modified**; awaiting explicit owner approval.
