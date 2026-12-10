# Minimum Publication Spacing & Deadline Safety Report

Tested in `test_06`, `test_07`, and `test_12` of [run_v2341_acceptance_tests.py](file:///d:/GTA%206/run_v2341_acceptance_tests.py):

- **18:20 Late `BIZ & TECH` vs `21:00` `FREE AI TOOL`:** `resolve_slot_publish_policy("INDIA_TOP5_2", now_ist=18:20)` computes `gap_min = 160.0m < 180m` and returns **`SKIPPED_MISSED_WINDOW`** (`Immediate publish would leave only 160.0m before FREE_AI_TOOL (< 180m)`). Never publishes both.
- **Cross-Midnight IST/UTC:** `23:30 IST` on `2026-12-31` -> `2026-12-31T18:00:00Z`; `00:30 IST` on `2027-01-01` -> `2026-12-31T19:00:00Z`.
- **Full-Batch Fallback Safety:** Updated `daily_orchestrator.py` so `execution_mode="full_batch"` resolves per-slot schedules via `resolve_slot_publish_policy()` instead of simultaneously publishing all 4 at `17:00 IST`.
- **Emergency Pause & Duplicate Triggers:** `paused: true` halts all slots (`check_due_slots` returns `[]`); `acquire_slot_reservation` blocks duplicate cron triggers.
