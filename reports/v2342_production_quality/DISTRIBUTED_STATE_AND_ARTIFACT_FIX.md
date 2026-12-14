# Distributed State & Artifact Provenance Fix (V2.3.4.2)

## 1. Stale `RUNNING` Reservation Fix (`daily_orchestrator.py`)
- Fixed the indentation bug where `else: any_failure = True` was misaligned in `run_cycle()`.
- When `execution_mode == "single_slot"` and `any_failure` occurs in live mode (`not dry_run`), `daily_orchestrator.py` explicitly calls `update_slot_reservation(date_compact, slot_id, exec_id, "FAILED", detail="Quality gate or upload failed", dry_run=dry_run)` and `persist_durable_state()` before `sys.exit(1)`.
- This prevents failed slots from remaining stuck in `RUNNING` state (as observed on Dec 10 for `20261210_INDIA_TOP5_1` and `20261210_INDIA_TOP5_2`).

## 2. Artifact Provenance Stamping
Every entry in `quality_reports.json` and `acoustic_validation.json` now records:
- `run_id` (`GITHUB_RUN_ID` or local `exec_id`)
- `commit_sha` (`GITHUB_SHA` or `git rev-parse HEAD`)
- `evaluated_at_utc` (ISO-8601 UTC timestamp)
- `video_hash` (SHA-256 of rendered `.mp4`)
- `audio_hash` (SHA-256 of `*_clean_voice.wav`)
